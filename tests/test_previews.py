# coding=utf-8
"""
lib/windows/previews.py - the preview pictures cut out of a downloaded index (docs/preview-thumbnails.md): one file
each under Kodi's temp folder, written once even when two threads ask at once (on Windows the second rename failed
once Kodi had the first open - seen live, 2026-10-20), and gone after clear(). The download itself needs a server;
it was checked against one by hand.
"""

from __future__ import absolute_import

import os
import shutil
import tempfile
import threading
import unittest

from kodienv import ENV

ENV.abort_requested = True
from lib.windows import previews  # noqa: E402
from lib.windows.bif_index import BifIndex  # noqa: E402

from .test_bif_index import build, jpeg  # noqa: E402


class PartAtTest(unittest.TestCase):
    # a two-file item: 55 minutes, then 50
    PARTS = [(11, 3300000), (12, 3000000)]

    def test_a_single_part(self):
        self.assertEqual(previews.part_at([(7, 6000000)], 1234567), (7, 1234567))

    def test_the_first_part(self):
        self.assertEqual(previews.part_at(self.PARTS, 0), (11, 0))
        self.assertEqual(previews.part_at(self.PARTS, 3299999), (11, 3299999))

    def test_into_the_second_part(self):
        self.assertEqual(previews.part_at(self.PARTS, 3300000), (12, 0))
        self.assertEqual(previews.part_at(self.PARTS, 4200000), (12, 900000))  # 1:10:00 is 15:00 into part 2

    def test_past_the_end(self):
        self.assertIsNone(previews.part_at(self.PARTS, 6300000))
        self.assertIsNone(previews.part_at([], 0))


class PreviewStoreTest(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp()
        self.store = previews.PreviewStore()
        self.store.folder = os.path.join(self.dir, previews.FOLDER)
        os.makedirs(self.store.folder)
        self.pictures = [jpeg(i) for i in range(6)]
        path = os.path.join(self.store.folder, '42.bif')
        with open(path, 'wb') as f:
            f.write(build(self.pictures))
        self.store._indexes['42'] = BifIndex(path)

    def tearDown(self):
        shutil.rmtree(self.dir, ignore_errors=True)

    def local(self, special):
        return os.path.join(self.store.folder, special.split(previews.FOLDER + '/', 1)[1])

    def test_a_picture_by_time(self):
        special = self.store.picture(42, 12000)
        self.assertEqual(special, 'special://temp/{0}/42/2.jpg'.format(previews.FOLDER))
        with open(self.local(special), 'rb') as f:
            self.assertEqual(f.read(), self.pictures[2])

    def test_written_once_and_reused(self):
        first = self.store.picture(42, 5000)
        mtime = os.path.getmtime(self.local(first))
        self.assertEqual(self.store.picture(42, 9999), first)
        self.assertEqual(os.path.getmtime(self.local(first)), mtime)

    def test_two_threads_asking_at_once(self):
        results, errors = [], []
        start = threading.Event()

        def ask():
            start.wait()
            try:
                results.append(self.store.picture(42, 20000))
            except Exception as e:  # pragma: no cover - the failure being guarded against
                errors.append(e)

        threads = [threading.Thread(target=ask) for _ in range(8)]
        for t in threads:
            t.start()
        start.set()
        for t in threads:
            t.join()
        self.assertEqual(errors, [])
        self.assertEqual(set(results), {'special://temp/{0}/42/4.jpg'.format(previews.FOLDER)})
        folder = os.path.join(self.store.folder, '42')
        self.assertEqual(os.listdir(folder), ['4.jpg'])

    def test_none_before_a_part_is_ready(self):
        self.assertIsNone(self.store.picture(7, 1000))
        self.assertEqual(self.store.peek(7, 1000), (None, False))

    def test_peek_reports_local_index_without_extracting_and_hits_after_write(self):
        self.assertEqual(self.store.peek(42, 12000), (None, True))
        self.assertFalse(os.path.exists(os.path.join(self.store.folder, '42', '2.jpg')))

        written = self.store.picture(42, 12000)
        self.assertEqual(self.store.peek(42, 12000), (written, True))

        self.store.clear()
        self.assertEqual(self.store.peek(42, 12000), (None, False))

    def test_clear(self):
        self.store.picture(42, 0)
        self.store.clear()
        self.assertIsNone(self.store.picture(42, 0))
        self.assertEqual(os.listdir(self.store.folder), [])

    def test_download_valid_bif_and_redacts_failure_tokens(self):
        from unittest import mock
        import requests
        from plexnet import http

        store = previews.PreviewStore()
        store.folder = os.path.join(self.dir, 'dl-bif')
        response = mock.Mock(status_code=200)
        response.iter_content.return_value = [build([jpeg(1), jpeg(2)])]
        server = mock.Mock(spec=['buildUrl'])
        server.buildUrl.return_value = 'https://example.invalid/preview?X-Plex-Token=secret123'
        with mock.patch.object(previews.util, 'MONITOR', mock.Mock(abortRequested=lambda: False)):
            with mock.patch.object(requests.Session, 'request', return_value=response):
                store._download(0, '42', '/index', server, None)
        self.assertTrue(store.picture(42, 0))
        self.assertNotIn('secret123', http.describeFailure(RuntimeError('failed https://x?X-Plex-Token=secret123')))

    def test_download_uses_trickplay_sheet_index_when_server_exposes_it(self):
        from unittest import mock
        from silonet import trickplay
        from .test_silonet_trickplay import TRICKPLAY, sheet

        store = previews.PreviewStore()
        store.folder = os.path.join(self.dir, 'dl-sheet')
        server = mock.Mock()
        server.trickplayIndex.return_value = trickplay.SheetIndex(TRICKPLAY, 'http://silo.lan', lambda url: sheet())
        with mock.patch.object(previews.util, 'MONITOR', mock.Mock(abortRequested=lambda: False)):
            store._download(0, '241', '/library/parts/241/indexes/sd', server, None)
        self.assertTrue(store.picture('241', 10000))
        server.buildUrl.assert_not_called()

    def test_superseded_download_cannot_delete_newer_generation(self):
        from unittest import mock
        import requests

        store = previews.PreviewStore()
        store.folder = os.path.join(self.dir, 'dl-race')
        server = mock.Mock(spec=['buildUrl'])
        server.buildUrl.return_value = 'https://example.invalid/preview'
        old, new = mock.Mock(status_code=200), mock.Mock(status_code=200)
        old.iter_content.return_value = [build([jpeg(1), jpeg(2)])]
        new.iter_content.return_value = [build([jpeg(3), jpeg(4)])]
        real_bif = previews.BifIndex
        ready = []

        def load(path):
            idx = real_bif(path)
            store.clear()
            with mock.patch.object(previews, 'BifIndex', real_bif):
                store._download(1, '42', '/new', server, None)
                ready.append(store.picture(42, 0))
            return idx

        with mock.patch.object(previews.util, 'MONITOR', mock.Mock(abortRequested=lambda: False)):
            with mock.patch.object(requests.Session, 'request', side_effect=[old, new]):
                with mock.patch.object(previews, 'BifIndex', side_effect=load):
                    store._download(0, '42', '/old', server, None)
        self.assertTrue(ready and ready[0])
        self.assertTrue(store.picture(42, 0))

    def test_clear_does_not_remove_reopened_part(self):
        from unittest import mock

        store = previews.PreviewStore()
        store.folder = os.path.join(self.dir, 'dl-clear-reopen')
        server = mock.Mock(spec=['buildUrl'])
        server.buildUrl.return_value = 'https://example.invalid/preview'
        response = mock.Mock(status_code=200)
        response.iter_content.return_value = [build([jpeg(1), jpeg(2)])]
        with (
            mock.patch.object(previews.util, 'MONITOR', mock.Mock(abortRequested=lambda: False)),
            mock.patch.object(previews.asyncadapter, 'PlainSession') as transport,
        ):
            transport.return_value.get.return_value = response
            store._download(0, '42', '/old', server, None)
            self.assertTrue(store.picture('42', 0))

            def reopen(index):
                store._download(1, '42', '/new', server, None)

            with mock.patch.object(store, '_closeIndex', side_effect=reopen):
                store.clear()
            self.assertTrue(store.picture('42', 0))

    def test_classic_preview_invalidates_slow_worker_on_cache_hit_and_schedules_markers(self):
        from unittest import mock
        from lib.windows import seekdialog
        from plexnet import plexplayer

        player = mock.Mock()
        player.getBifUrl.return_value = plexplayer.SILO_PREVIEWS
        player.media.parts = [mock.Mock(id=42)]
        player.media.parts[0].duration.asInt.return_value = 120000
        dialog = mock.Mock(
            initialized=True, no_spoilers=[], _classicPreviewsStarted=True, _classicPreviewGen=0, _classicMarkerGen=0
        )
        dialog.handler.player.playerObject = player
        pending = []

        def spawn(*args, **kw):
            return mock.Mock(start=lambda: pending.append(kw['target']))

        lookup = seekdialog.SeekDialog._resolveClassicPreviewUrl
        with (
            mock.patch.object(previews.store, 'peek', side_effect=[(None, True), ('second.jpg', True)]),
            mock.patch.object(previews.store, 'picture', return_value='first.jpg'),
            mock.patch.object(seekdialog.threading, 'Thread', side_effect=spawn),
        ):
            lookup(dialog, 0, 5)
            second = lookup(dialog, 30000, 50)
            self.assertEqual(second, 'second.jpg')
            dialog.setProperty('bif.image', second)
            pending.pop()()
            self.assertEqual(dialog.setProperty.call_args.args, ('bif.image', 'second.jpg'))

        # Marker call without bifx schedules extraction and notifies callback
        applied = []
        with (
            mock.patch.object(seekdialog.util, 'MONITOR', mock.Mock(abortRequested=lambda: False)),
            mock.patch.object(previews.store, 'peek', return_value=(None, True)),
            mock.patch.object(previews.store, 'picture', return_value='chapter.jpg'),
            mock.patch.object(seekdialog.threading, 'Thread', side_effect=spawn),
        ):
            lookup(dialog, 0, on_ready=applied.append)
            self.assertEqual(len(pending), 1)
            pending.pop()()
            self.assertEqual(applied, ['chapter.jpg'])


if __name__ == '__main__':
    unittest.main()
