
"""Regression tests for PyRIM progress monitoring."""

import unittest

import tkinter as tk

from queue import Queue
from threading import current_thread, main_thread
from unittest.mock import Mock, patch

from pyrim.gui.progress import (
    PROGRESS_STAGES,
    PROGRESS_TRANSLATIONS,
    ProgressState,
    ProgressReporter,
    ProgressWindow,
    ProcessingCancelled,
)


class TestProgressState(unittest.TestCase):

    """Verify the independent corpus processing state."""

    def test_initial_state(self):
        """Initialize all counters and processing properties."""

        state = ProgressState(total=9)

        self.assertEqual(state.total, 9)
        self.assertEqual(state.processed, 0)
        self.assertEqual(state.failed, 0)
        self.assertEqual(state.completed, 0)
        self.assertEqual(state.remaining, 9)
        self.assertEqual(state.percentage, 0.0)
        self.assertEqual(state.current_file, "")
        self.assertEqual(state.stage, "initializing")

    def test_invalid_total(self):
        """Reject invalid corpus sizes."""

        invalid_totals = [
            -1,
            -10,
            1.5,
            "9",
            None,
            True,
            False,
        ]

        for total in invalid_totals:

            with self.subTest(total=total):

                with self.assertRaises(ValueError):

                    ProgressState(total=total)

    def test_empty_corpus(self):
        """Handle an empty corpus without division by zero."""

        state = ProgressState(total=0)

        self.assertEqual(state.completed, 0)
        self.assertEqual(state.remaining, 0)
        self.assertEqual(state.percentage, 0.0)

        self.assertTrue(
            state.validate_completion()
        )

    def test_start_score(self):
        """Register an active score without modifying counters."""

        state = ProgressState(total=3)

        state.start_score("score.musicxml")

        self.assertEqual(
            state.current_file,
            "score.musicxml"
        )

        self.assertEqual(state.stage, "processing")
        self.assertEqual(state.completed, 0)
        self.assertEqual(state.remaining, 3)
        self.assertEqual(state.percentage, 0.0)

    def test_invalid_filename(self):
        """Reject invalid score filenames."""

        state = ProgressState(total=1)

        invalid_names = [
            "",
            " ",
            None,
            123,
            [],
        ]

        for filename in invalid_names:

            with self.subTest(filename=filename):

                with self.assertRaises(ValueError):

                    state.start_score(filename)

                self.assertEqual(
                    state.current_file,
                    ""
                )

    def test_duplicate_active_score(self):
        """Prevent overlapping score processing."""

        state = ProgressState(total=2)

        state.start_score("first.musicxml")

        with self.assertRaises(RuntimeError):

            state.start_score("second.musicxml")

        self.assertEqual(
            state.current_file,
            "first.musicxml"
        )

    def test_successful_score(self):
        """Increment only the successful processing counter."""

        state = ProgressState(total=3)

        state.start_score("score.musicxml")

        state.finish_score(True)

        self.assertEqual(state.processed, 1)
        self.assertEqual(state.failed, 0)
        self.assertEqual(state.completed, 1)
        self.assertEqual(state.remaining, 2)
        self.assertEqual(state.current_file, "")

    def test_failed_score(self):
        """Increment only the failed processing counter."""

        state = ProgressState(total=3)

        state.start_score("invalid.musicxml")

        state.finish_score(False)

        self.assertEqual(state.processed, 0)
        self.assertEqual(state.failed, 1)
        self.assertEqual(state.completed, 1)
        self.assertEqual(state.remaining, 2)
        self.assertEqual(state.current_file, "")

    def test_invalid_score_status(self):
        """Require an actual boolean processing status."""

        state = ProgressState(total=1)

        state.start_score("score.musicxml")

        invalid_statuses = [
            0,
            1,
            "True",
            "False",
            None,
            [],
        ]

        for status in invalid_statuses:

            with self.subTest(status=status):

                with self.assertRaises(TypeError):

                    state.finish_score(status)

                self.assertEqual(state.completed, 0)

                self.assertEqual(
                    state.current_file,
                    "score.musicxml"
                )

    def test_finish_without_active_score(self):
        """Reject completion when no score is active."""

        state = ProgressState(total=1)

        with self.assertRaises(RuntimeError):

            state.finish_score(True)

    def test_processing_percentage(self):
        """Calculate progress from successful and failed scores."""

        state = ProgressState(total=4)

        outcomes = [
            (True, 25.0),
            (False, 50.0),
            (True, 75.0),
            (False, 100.0),
        ]

        for index, (success, percentage) in enumerate(outcomes):

            state.start_score(
                f"score_{index}.musicxml"
            )

            state.finish_score(success)

            self.assertAlmostEqual(
                state.percentage,
                percentage
            )

        self.assertEqual(state.processed, 2)
        self.assertEqual(state.failed, 2)
        self.assertEqual(state.remaining, 0)

    def test_corpus_completed_stage(self):
        """Update the stage when every score is accounted for."""

        state = ProgressState(total=1)

        state.start_score("score.musicxml")

        state.finish_score(True)

        self.assertEqual(
            state.stage,
            "corpus_completed"
        )

    def test_exceed_total_scores(self):
        """Prevent processing beyond the declared corpus size."""

        state = ProgressState(total=1)

        state.start_score("first.musicxml")

        state.finish_score(True)

        with self.assertRaises(RuntimeError):

            state.start_score("second.musicxml")

        self.assertEqual(state.completed, 1)
        self.assertEqual(state.remaining, 0)

    def test_valid_processing_stages(self):
        """Accept every registered processing stage."""

        state = ProgressState(total=1)

        for stage in sorted(PROGRESS_STAGES):

            with self.subTest(stage=stage):

                state.set_stage(stage)

                self.assertEqual(
                    state.stage,
                    stage
                )

    def test_invalid_processing_stages(self):
        """Reject unknown stages and interface-only labels."""

        state = ProgressState(total=1)

        invalid_stages = [
            "",
            " ",
            None,
            123,
            True,
            [],
            {},
            "unknown_stage",
            "window_title",
            "title",
            "score_counter",
            "processed",
            "failed",
            "remaining",
            "elapsed_time",
        ]

        for stage in invalid_stages:

            with self.subTest(stage=stage):

                with self.assertRaises(ValueError):

                    state.set_stage(stage)

                self.assertEqual(
                    state.stage,
                    "initializing"
                )

    def test_translation_coverage(self):
        """Ensure every processing stage is translated."""

        for language in ("en", "es"):

            translations = PROGRESS_TRANSLATIONS[language]

            for stage in PROGRESS_STAGES:

                with self.subTest(
                    language=language,
                    stage=stage
                ):

                    self.assertIn(
                        stage,
                        translations
                    )

                    self.assertTrue(
                        translations[stage].strip()
                    )

    def test_elapsed_seconds(self):
        """Calculate elapsed time using a controlled clock."""

        state = ProgressState(total=1)

        state.started_at = 100.0

        with patch(
            "pyrim.gui.progress.monotonic",
            return_value=125.5
        ):

            self.assertAlmostEqual(
                state.elapsed_seconds,
                25.5
            )

    def test_elapsed_time_format(self):
        """Format elapsed time as HH:MM:SS."""

        state = ProgressState(total=1)

        state.started_at = 100.0

        cases = [
            (0, "00:00:00"),
            (59, "00:00:59"),
            (60, "00:01:00"),
            (3599, "00:59:59"),
            (3600, "01:00:00"),
            (3661, "01:01:01"),
            (90061, "25:01:01"),
        ]

        for seconds, expected in cases:

            with self.subTest(seconds=seconds):

                with patch(
                    "pyrim.gui.progress.monotonic",
                    return_value=100.0 + seconds
                ):

                    self.assertEqual(
                        state.elapsed_formatted,
                        expected
                    )

    def test_valid_completion(self):
        """Accept fully accounted corpora with partial failures."""

        state = ProgressState(total=3)

        for index, success in enumerate(
            [True, False, True]
        ):

            state.start_score(
                f"score_{index}.musicxml"
            )

            state.finish_score(success)

        self.assertTrue(
            state.validate_completion()
        )

    def test_incomplete_corpus(self):
        """Reject completion when scores remain unprocessed."""

        state = ProgressState(total=2)

        state.start_score("first.musicxml")

        state.finish_score(True)

        with self.assertRaisesRegex(
            RuntimeError,
            "Incomplete corpus processing"
        ):

            state.validate_completion()

    def test_completion_with_active_score(self):
        """Reject completion while a score remains active."""

        state = ProgressState(total=1)

        state.start_score("unfinished.musicxml")

        with self.assertRaisesRegex(
            RuntimeError,
            "active score"
        ):

            state.validate_completion()



class TestProgressReporter(unittest.TestCase):

    """Verify thread-independent progress event publication."""

    def setUp(self):

        self.event_queue = Queue()

        self.reporter = ProgressReporter(
            self.event_queue
        )

    def test_start_score_event(self):
        """Publish the filename of the active score."""

        self.reporter.start_score(
            "score.musicxml"
        )

        self.assertEqual(
            self.event_queue.get_nowait(),
            ("start_score", "score.musicxml")
        )

        self.assertTrue(
            self.event_queue.empty()
        )

    def test_successful_score_event(self):
        """Publish successful score processing."""

        self.reporter.finish_score(True)

        self.assertEqual(
            self.event_queue.get_nowait(),
            ("finish_score", True)
        )

    def test_failed_score_event(self):
        """Publish unsuccessful score processing."""

        self.reporter.finish_score(False)

        self.assertEqual(
            self.event_queue.get_nowait(),
            ("finish_score", False)
        )

    def test_processing_stage_event(self):
        """Publish changes in the processing stage."""

        self.reporter.set_stage(
            "calculating_ink"
        )

        self.assertEqual(
            self.event_queue.get_nowait(),
            ("set_stage", "calculating_ink")
        )

    def test_error_event(self):
        """Preserve the original exception object."""

        original_error = RuntimeError(
            "Processing failed"
        )

        self.reporter.report_error(
            original_error
        )

        event, payload = (
            self.event_queue.get_nowait()
        )

        self.assertEqual(
            event,
            "error"
        )

        self.assertIs(
            payload,
            original_error
        )

    def test_done_event(self):
        """Preserve the final result without modification."""

        result = (
            [["score.musicxml", 10]],
            {"variance": 0.95}
        )

        self.reporter.report_done(
            result
        )

        event, payload = (
            self.event_queue.get_nowait()
        )

        self.assertEqual(
            event,
            "done"
        )

        self.assertIs(
            payload,
            result
        )

    def test_event_sequence(self):
        """Preserve the chronological order of processing events."""

        self.reporter.start_score(
            "first.musicxml"
        )

        self.reporter.set_stage(
            "gathering_header"
        )

        self.reporter.set_stage(
            "calculating_ink"
        )

        self.reporter.finish_score(True)

        self.reporter.start_score(
            "second.musicxml"
        )

        self.reporter.finish_score(False)

        self.reporter.set_stage(
            "calculating_pca"
        )

        self.reporter.report_done(
            "final_result"
        )

        expected_events = [
            ("start_score", "first.musicxml"),
            ("set_stage", "gathering_header"),
            ("set_stage", "calculating_ink"),
            ("finish_score", True),
            ("start_score", "second.musicxml"),
            ("finish_score", False),
            ("set_stage", "calculating_pca"),
            ("done", "final_result"),
        ]

        actual_events = []

        while not self.event_queue.empty():

            actual_events.append(
                self.event_queue.get_nowait()
            )

        self.assertEqual(
            actual_events,
            expected_events
        )


    def test_initial_cancellation_state(self):
        """Initialize the reporter without a cancellation request."""

        self.assertFalse(
            self.reporter.cancellation_requested
        )

        self.reporter.check_cancelled()

    def test_request_cancel(self):
        """Activate the cooperative cancellation signal."""

        self.reporter.request_cancel()

        self.assertTrue(
            self.reporter.cancellation_requested
        )

        # Repeated requests must preserve the cancellation state.

        self.reporter.request_cancel()

        self.assertTrue(
            self.reporter.cancellation_requested
        )

    def test_check_cancelled_raises_exception(self):
        """Raise the specific exception after cancellation."""

        self.reporter.request_cancel()

        with self.assertRaises(ProcessingCancelled):

            self.reporter.check_cancelled()

    def test_report_cancelled(self):
        """Publish cancellation as a distinct terminal event."""

        self.reporter.report_cancelled()

        self.assertEqual(
            self.reporter.event_queue.get_nowait(),
            ("cancelled", None)
        )

        self.assertTrue(
            self.reporter.event_queue.empty()
        )

class TestProgressEventHandling(unittest.TestCase):

    """Verify event consumption and critical error handling."""

    def make_window(self, total=1):

        window = ProgressWindow.__new__(
            ProgressWindow
        )

        window.state = ProgressState(total=total)

        window.root = Mock()

        window.refresh = Mock()

        window.event_queue = Queue()

        window.reporter = ProgressReporter(
            window.event_queue
        )

        window._closed = False

        window._poll_id = None

        window._worker = Mock()

        window._worker.is_alive.return_value = False

        window._worker_done = False

        window._worker_result = None

        window._worker_error = None

        window._worker_cancelled = False

        return window

    def enqueue_scores(self, window, outcomes):

        for index, success in enumerate(outcomes):

            window.event_queue.put(
                ("start_score", f"score_{index}.musicxml")
            )

            window.event_queue.put(
                ("finish_score", success)
            )

    def test_successful_corpus(self):
        """Complete a corpus without processing failures."""

        window = self.make_window(total=3)

        self.enqueue_scores(
            window,
            [True, True, True]
        )

        result = object()

        window.event_queue.put(
            ("done", result)
        )

        window._poll_events()

        self.assertEqual(window.state.processed, 3)
        self.assertEqual(window.state.failed, 0)
        self.assertEqual(window.state.remaining, 0)
        self.assertEqual(window.state.percentage, 100.0)
        self.assertEqual(window.state.stage, "completed")

        self.assertTrue(window._worker_done)
        self.assertIs(window._worker_result, result)
        self.assertIsNone(window._worker_error)

        window.root.quit.assert_called_once()

    def test_cancelled_corpus_with_pending_scores(self):
        """Accept cancellation without counting pending scores as failures."""

        window = self.make_window(total=5)

        self.enqueue_scores(
            window,
            [True, True]
        )

        window.reporter.start_score("interrupted.musicxml")

        window.reporter.request_cancel()

        window.reporter.report_cancelled()

        window._poll_events()

        self.assertEqual(window.state.processed, 2)
        self.assertEqual(window.state.failed, 0)
        self.assertEqual(window.state.remaining, 3)
        self.assertEqual(window.state.percentage, 40.0)
        self.assertEqual(window.state.current_file, "")
        self.assertEqual(window.state.stage, "cancelled")

        self.assertTrue(window._worker_done)
        self.assertTrue(window._worker_cancelled)
        self.assertIsNone(window._worker_result)
        self.assertIsNone(window._worker_error)

        self.assertTrue(window.event_queue.empty())

        window.root.quit.assert_called_once()


    def test_cancellation_before_done_event(self):
        """Discard completed results when cancellation was requested."""

        window = self.make_window(total=3)

        self.enqueue_scores(
            window,
            [True, True, True]
        )

        result = object()

        window.reporter.report_done(result)

        # Request cancellation before the GUI consumes the terminal event.

        window.reporter.request_cancel()

        window._poll_events()

        self.assertEqual(window.state.processed, 3)
        self.assertEqual(window.state.failed, 0)
        self.assertEqual(window.state.remaining, 0)
        self.assertEqual(window.state.percentage, 100.0)
        self.assertEqual(window.state.stage, "cancelled")

        self.assertTrue(window._worker_done)
        self.assertTrue(window._worker_cancelled)
        self.assertIsNone(window._worker_result)
        self.assertIsNone(window._worker_error)

        self.assertTrue(window.event_queue.empty())

        window.root.quit.assert_called_once()


    def test_partial_processing_failures(self):
        """Complete a corpus containing failed scores."""

        window = self.make_window(total=3)

        self.enqueue_scores(
            window,
            [True, False, True]
        )

        window.event_queue.put(
            ("done", "result")
        )

        window._poll_events()

        self.assertEqual(window.state.processed, 2)
        self.assertEqual(window.state.failed, 1)
        self.assertEqual(window.state.remaining, 0)
        self.assertEqual(window.state.percentage, 100.0)
        self.assertEqual(window.state.stage, "completed")

        self.assertIsNone(window._worker_error)

        window.root.quit.assert_called_once()

    def test_fully_failed_corpus(self):
        """Complete a corpus without successful results."""

        window = self.make_window(total=3)

        self.enqueue_scores(
            window,
            [False, False, False]
        )

        window.event_queue.put(
            ("done", ([], None))
        )

        window._poll_events()

        self.assertEqual(window.state.processed, 0)
        self.assertEqual(window.state.failed, 3)
        self.assertEqual(window.state.remaining, 0)
        self.assertEqual(window.state.percentage, 100.0)
        self.assertEqual(window.state.stage, "no_results")

        self.assertEqual(
            window._worker_result,
            ([], None)
        )

        self.assertIsNone(window._worker_error)

        window.root.quit.assert_called_once()

    def test_empty_corpus(self):
        """Accept normal completion of an empty corpus."""

        window = self.make_window(total=0)

        window.event_queue.put(
            ("done", ([], None))
        )

        window._poll_events()

        self.assertEqual(window.state.completed, 0)
        self.assertEqual(window.state.remaining, 0)
        self.assertEqual(window.state.percentage, 0.0)
        self.assertEqual(window.state.stage, "no_results")

        self.assertTrue(window._worker_done)

        self.assertIsNone(window._worker_error)

        window.root.quit.assert_called_once()

    def test_worker_exception(self):
        """Preserve the original worker exception."""

        window = self.make_window()

        original_error = ValueError(
            "Processing failed"
        )

        window.event_queue.put(
            ("error", original_error)
        )

        window._poll_events()

        self.assertIs(
            window._worker_error,
            original_error
        )

        self.assertTrue(window._worker_done)

        self.assertEqual(
            window.state.stage,
            "error"
        )

        window.root.quit.assert_called_once()

    def test_unknown_event(self):
        """Reject an unknown progress event."""

        window = self.make_window()

        window.event_queue.put(
            ("unknown", None)
        )

        window.event_queue.put(
            ("done", None)
        )

        window._poll_events()

        self.assertIsInstance(
            window._worker_error,
            RuntimeError
        )

        self.assertIn(
            "Unknown progress event",
            str(window._worker_error)
        )

        self.assertTrue(window._worker_done)

        self.assertTrue(window.event_queue.empty())

        self.assertIsNone(window._worker_result)

        window.root.quit.assert_called_once()

    def test_malformed_events(self):
        """Reject messages that violate the event structure."""

        invalid_messages = [
            None,
            "invalid",
            ("invalid",),
            ("invalid", None, None),
            ["start_score", "score.musicxml"],
        ]

        for message in invalid_messages:

            with self.subTest(message=message):

                window = self.make_window()

                window.event_queue.put(message)

                window.event_queue.put(
                    ("done", None)
                )

                window._poll_events()

                self.assertIsInstance(
                    window._worker_error,
                    RuntimeError
                )

                self.assertTrue(
                    window._worker_done
                )

                self.assertEqual(
                    window.state.stage,
                    "error"
                )

                window.root.quit.assert_called_once()

    def test_invalid_processing_stage(self):
        """Reject unknown processing stages."""

        window = self.make_window()

        window.event_queue.put(
            ("set_stage", "invalid_stage")
        )

        window.event_queue.put(
            ("done", None)
        )

        window._poll_events()

        self.assertIsInstance(
            window._worker_error,
            ValueError
        )

        self.assertEqual(
            window.state.stage,
            "error"
        )

        window.root.quit.assert_called_once()

    def test_missing_terminal_event(self):
        """Detect a terminated worker without a final event."""

        window = self.make_window()

        window._poll_events()

        self.assertIsInstance(
            window._worker_error,
            RuntimeError
        )

        self.assertIn(
            "without reporting a final event",
            str(window._worker_error)
        )

        self.assertFalse(window._worker_done)

        window.root.quit.assert_called_once()

    def test_preserve_first_exception(self):
        """Prevent subsequent exceptions from replacing the first."""

        window = self.make_window()

        first_error = RuntimeError(
            "First error"
        )

        second_error = ValueError(
            "Second error"
        )

        window._register_worker_error(first_error)

        window._register_worker_error(second_error)

        self.assertIs(
            window._worker_error,
            first_error
        )

        self.assertEqual(
            window.state.stage,
            "error"
        )

    def test_invalid_exception_payload(self):
        """Convert invalid exception payloads into runtime errors."""

        window = self.make_window()

        window.event_queue.put(
            ("error", "Not an exception")
        )

        window._poll_events()

        self.assertIsInstance(
            window._worker_error,
            RuntimeError
        )

        self.assertIn(
            "Invalid worker exception",
            str(window._worker_error)
        )

        window.root.quit.assert_called_once()

    def test_active_worker_monitoring(self):
        """Continue polling while the worker remains active."""

        window = self.make_window()

        window._worker.is_alive.return_value = True

        window._poll_events()

        window.root.quit.assert_not_called()

        window.root.after.assert_called_once_with(
            50,
            window._poll_events
        )

    def test_terminal_event_before_worker_termination(self):
        """Wait for actual worker termination after receiving done."""

        window = self.make_window(total=1)

        window._worker.is_alive.return_value = True

        self.enqueue_scores(
            window,
            [True]
        )

        window.event_queue.put(
            ("done", "result")
        )

        window._poll_events()

        self.assertTrue(window._worker_done)

        window.root.quit.assert_not_called()

        window.root.after.assert_called_once()

        window._worker.is_alive.return_value = False

        window._poll_events()

        window.root.quit.assert_called_once()

        self.assertIsNone(window._worker_error)

    def test_large_event_queue(self):
        """Consume large queues over multiple polling cycles."""

        window = self.make_window(total=1)

        window.event_queue.put(
            ("start_score", "score.musicxml")
        )

        for _ in range(120):

            window.event_queue.put(
                ("set_stage", "calculating_ink")
            )

        window.event_queue.put(
            ("finish_score", True)
        )

        window.event_queue.put(
            ("done", "result")
        )

        window._poll_events()

        self.assertFalse(window._worker_done)

        window.root.quit.assert_not_called()

        self.assertEqual(
            window.event_queue.qsize(),
            23
        )

        window._poll_events()

        self.assertTrue(window._worker_done)

        self.assertEqual(
            window._worker_result,
            "result"
        )

        self.assertIsNone(window._worker_error)

        self.assertTrue(window.event_queue.empty())

        window.root.quit.assert_called_once()

    def test_incomplete_corpus(self):
        """Reject completion when scores remain unaccounted for."""

        window = self.make_window(total=3)

        self.enqueue_scores(
            window,
            [True, False]
        )

        window.event_queue.put(
            ("done", "invalid result")
        )

        window._poll_events()

        self.assertIsInstance(
            window._worker_error,
            RuntimeError
        )

        self.assertIn(
            "Incomplete corpus processing",
            str(window._worker_error)
        )

        self.assertIsNone(window._worker_result)

        self.assertEqual(
            window.state.stage,
            "error"
        )

        window.root.quit.assert_called_once()

    def test_completion_with_active_score(self):
        """Reject completion with an unfinished score."""

        window = self.make_window()

        window.event_queue.put(
            ("start_score", "unfinished.musicxml")
        )

        window.event_queue.put(
            ("done", "invalid result")
        )

        window._poll_events()

        self.assertIsInstance(
            window._worker_error,
            RuntimeError
        )

        self.assertIn(
            "active score",
            str(window._worker_error)
        )

        self.assertIsNone(window._worker_result)

        window.root.quit.assert_called_once()

    def test_event_after_completion(self):
        """Reject events published after a terminal event."""

        window = self.make_window(total=1)

        self.enqueue_scores(
            window,
            [True]
        )

        window.event_queue.put(
            ("done", "result")
        )

        window.event_queue.put(
            ("set_stage", "processing")
        )

        window._poll_events()

        self.assertIsInstance(
            window._worker_error,
            RuntimeError
        )

        self.assertIn(
            "Unexpected event after worker completion",
            str(window._worker_error)
        )

        self.assertEqual(
            window.state.stage,
            "error"
        )

        window.root.quit.assert_called_once()

    def test_refresh_failure(self):
        """Preserve graphical update failures without stopping polling."""

        window = self.make_window()

        original_error = RuntimeError(
            "Graphical update failed"
        )

        window.refresh.side_effect = original_error

        window.event_queue.put(
            ("start_score", "score.musicxml")
        )

        window.event_queue.put(
            ("done", None)
        )

        window._poll_events()

        self.assertIs(
            window._worker_error,
            original_error
        )

        self.assertTrue(window._worker_done)

        self.assertTrue(window.event_queue.empty())

        self.assertEqual(
            window.state.stage,
            "error"
        )

        window.root.quit.assert_called_once()

    def test_closed_window_ignores_polling(self):
        """Avoid graphical operations after window closure."""

        window = self.make_window()

        window._closed = True

        window.event_queue.put(
            ("start_score", "score.musicxml")
        )

        window._poll_events()

        self.assertEqual(
            window.event_queue.qsize(),
            1
        )

        window.refresh.assert_not_called()

        window.root.quit.assert_not_called()

        window.root.after.assert_not_called()



class TestProgressLifecycle(unittest.TestCase):

    """Verify worker lifecycle and safe graphical resource cleanup."""

    def make_window(self):

        window = ProgressWindow.__new__(
            ProgressWindow
        )

        window.state = ProgressState(total=1)

        window.root = Mock()

        window.refresh = Mock()

        window.event_queue = Queue()

        window.reporter = ProgressReporter(
            window.event_queue
        )

        window._closed = False

        window._timer_id = None

        window._poll_id = None

        window._worker = None

        window._worker_done = False

        window._worker_result = None

        window._worker_error = None

        window._worker_cancelled = False

        return window

    def test_worker_initialization(self):
        """Create a non-daemon worker and schedule event polling."""

        window = self.make_window()

        target = Mock()

        with patch(
            "pyrim.gui.progress.Thread"
        ) as mock_thread:

            worker = mock_thread.return_value

            window.start_worker(
                target,
                "argument",
                parameter=10
            )

        mock_thread.assert_called_once()

        arguments = mock_thread.call_args.kwargs

        self.assertEqual(
            arguments["name"],
            "PyRIM-Worker"
        )

        self.assertFalse(
            arguments["daemon"]
        )

        self.assertTrue(
            callable(arguments["target"])
        )

        self.assertIs(
            window._worker,
            worker
        )

        worker.start.assert_called_once()

        window.root.after.assert_called_once_with(
            0,
            window._poll_events
        )

        self.assertIs(
            window._poll_id,
            window.root.after.return_value
        )

    def test_worker_argument_forwarding(self):
        """Forward positional and keyword arguments to the target."""

        window = self.make_window()

        result = object()

        target = Mock(return_value=result)

        with patch(
            "pyrim.gui.progress.Thread"
        ) as mock_thread:

            window.start_worker(
                target,
                "argument",
                parameter=10
            )

            execute = (
                mock_thread.call_args.kwargs["target"]
            )

            execute()

        target.assert_called_once_with(
            window.reporter,
            "argument",
            parameter=10
        )

        event, payload = (
            window.event_queue.get_nowait()
        )

        self.assertEqual(event, "done")

        self.assertIs(payload, result)

    def test_worker_exception_publication(self):
        """Publish the original exception raised by the target."""

        window = self.make_window()

        original_error = ValueError(
            "Processing failed"
        )

        target = Mock(
            side_effect=original_error
        )

        with patch(
            "pyrim.gui.progress.Thread"
        ) as mock_thread:

            window.start_worker(target)

            execute = (
                mock_thread.call_args.kwargs["target"]
            )

            execute()

        event, payload = (
            window.event_queue.get_nowait()
        )

        self.assertEqual(event, "error")

        self.assertIs(
            payload,
            original_error
        )

    def test_invalid_worker_target(self):
        """Reject non-callable processing targets."""

        window = self.make_window()

        for target in (None, 123, "invalid"):

            with self.subTest(target=target):

                with self.assertRaises(TypeError):

                    window.start_worker(target)

                self.assertIsNone(
                    window._worker
                )

        window.root.after.assert_not_called()

    def test_duplicate_worker(self):
        """Prevent multiple workers in the same progress window."""

        window = self.make_window()

        window._worker = Mock()

        with self.assertRaisesRegex(
            RuntimeError,
            "already been started"
        ):

            window.start_worker(
                lambda reporter: None
            )

    def test_worker_on_closed_window(self):
        """Prevent processing after the window has been closed."""

        window = self.make_window()

        window._closed = True

        with self.assertRaisesRegex(
            RuntimeError,
            "already closed"
        ):

            window.start_worker(
                lambda reporter: None
            )

    def test_worker_start_failure(self):
        """Restore worker state when thread startup fails."""

        window = self.make_window()

        original_error = RuntimeError(
            "Unable to start thread"
        )

        with patch(
            "pyrim.gui.progress.Thread"
        ) as mock_thread:

            worker = mock_thread.return_value

            worker.ident = None

            worker.start.side_effect = original_error

            with self.assertRaises(RuntimeError) as context:

                window.start_worker(
                    lambda reporter: None
                )

        self.assertIs(
            context.exception,
            original_error
        )

        self.assertIsNone(window._worker)

        window.root.after.assert_not_called()

    def test_stop_timer(self):
        """Cancel the registered timer callback."""

        window = self.make_window()

        window._timer_id = "timer_callback"

        window._stop_timer()

        window.root.after_cancel.assert_called_once_with(
            "timer_callback"
        )

        self.assertIsNone(window._timer_id)

    def test_stop_polling(self):
        """Cancel the registered polling callback."""

        window = self.make_window()

        window._poll_id = "poll_callback"

        window._stop_polling()

        window.root.after_cancel.assert_called_once_with(
            "poll_callback"
        )

        self.assertIsNone(window._poll_id)

    def test_stop_unregistered_callbacks(self):
        """Avoid cancelling nonexistent callbacks."""

        window = self.make_window()

        window._stop_timer()

        window._stop_polling()

        window.root.after_cancel.assert_not_called()

    def test_normal_cleanup(self):
        """Cancel callbacks and destroy graphical resources."""

        window = self.make_window()

        window._timer_id = "timer_callback"

        window._poll_id = "poll_callback"

        window.close()

        self.assertTrue(window._closed)

        self.assertIsNone(window._timer_id)

        self.assertIsNone(window._poll_id)

        self.assertEqual(
            window.root.after_cancel.call_count,
            2
        )

        window.root.destroy.assert_called_once()

    def test_repeated_cleanup(self):
        """Make repeated closure harmless."""

        window = self.make_window()

        window.close()

        window.close()

        window.root.destroy.assert_called_once()

    def test_cleanup_with_active_worker(self):
        """Prevent closure while processing remains active."""

        window = self.make_window()

        window._worker = Mock()

        window._worker.is_alive.return_value = True

        with self.assertRaisesRegex(
            RuntimeError,
            "while the worker is running"
        ):

            window.close()

        self.assertFalse(window._closed)

        window.root.destroy.assert_not_called()

    def test_independent_cleanup_operations(self):
        """Continue cleanup even if one operation fails."""

        window = self.make_window()

        original_error = RuntimeError(
            "Timer cancellation failed"
        )

        window._stop_timer = Mock(
            side_effect=original_error
        )

        window._stop_polling = Mock()

        with self.assertRaises(ExceptionGroup) as context:

            window.close()

        self.assertEqual(
            len(context.exception.exceptions),
            1
        )

        self.assertIs(
            context.exception.exceptions[0],
            original_error
        )

        window._stop_polling.assert_called_once()

        window.root.destroy.assert_called_once()

    def test_multiple_cleanup_errors(self):
        """Preserve every cleanup exception."""

        window = self.make_window()

        errors = [
            RuntimeError("Timer error"),
            RuntimeError("Polling error"),
            RuntimeError("Window error"),
        ]

        window._stop_timer = Mock(
            side_effect=errors[0]
        )

        window._stop_polling = Mock(
            side_effect=errors[1]
        )

        window.root.destroy.side_effect = errors[2]

        with self.assertRaises(ExceptionGroup) as context:

            window.close()

        self.assertEqual(
            context.exception.exceptions,
            tuple(errors)
        )

    def test_original_exception_preservation(self):
        """Prevent cleanup errors from hiding processing errors."""

        window = self.make_window()

        original_error = ValueError(
            "Original processing error"
        )

        window.start_worker = Mock(
            side_effect=original_error
        )

        window.close = Mock(
            side_effect=RuntimeError("Cleanup error")
        )

        with self.assertRaises(ValueError) as context:

            window.run(
                lambda reporter: None
            )

        self.assertIs(
            context.exception,
            original_error
        )

        self.assertTrue(
            any(
                "Cleanup error" in note
                for note in original_error.__notes__
            )
        )

    def test_run_returns_worker_result(self):
        """Return the original worker result and close the window."""

        window = self.make_window()

        worker = Mock()

        worker.is_alive.return_value = False

        result = object()

        def simulate_start(*args, **kwargs):

            window._worker = worker

            window._worker_done = True

            window._worker_result = result

        window.start_worker = Mock(
            side_effect=simulate_start
        )

        returned_result = window.run(
            lambda reporter: None
        )

        self.assertIs(
            returned_result,
            result
        )

        worker.join.assert_called_once()

        window.root.mainloop.assert_called_once()

        window.root.destroy.assert_called_once()

        self.assertTrue(window._closed)


    def test_run_propagates_cancellation(self):
        """Propagate cancellation after worker termination and cleanup."""

        window = self.make_window()

        worker = Mock()

        worker.is_alive.return_value = False

        def simulate_start(*args, **kwargs):

            window._worker = worker

            window._worker_done = True

            window._worker_cancelled = True

        window.start_worker = Mock(
            side_effect=simulate_start
        )

        with self.assertRaises(ProcessingCancelled):

            window.run(
                lambda reporter: None
            )

        worker.join.assert_called_once()

        window.root.mainloop.assert_called_once()

        window.root.destroy.assert_called_once()

        self.assertTrue(window._closed)

        self.assertTrue(window._worker_cancelled)

        self.assertIsNone(window._worker_result)

        self.assertIsNone(window._worker_error)


    def test_run_propagates_worker_exception(self):
        """Propagate a worker exception after normal thread termination."""

        window = self.make_window()

        worker = Mock()

        worker.is_alive.return_value = False

        original_error = ValueError(
            "Worker processing failed"
        )

        def simulate_start(*args, **kwargs):

            window._worker = worker

            window._worker_done = True

            window._worker_error = original_error

        window.start_worker = Mock(
            side_effect=simulate_start
        )

        with self.assertRaises(ValueError) as context:

            window.run(
                lambda reporter: None
            )

        self.assertIs(
            context.exception,
            original_error
        )

        worker.join.assert_called_once()

        window.root.destroy.assert_called_once()

        self.assertTrue(window._closed)

    def test_premature_event_loop_termination(self):
        """Detect an event loop that terminates before the worker."""

        window = self.make_window()

        worker = Mock()

        worker.is_alive.return_value = True

        def simulate_join():

            worker.is_alive.return_value = False

        worker.join.side_effect = simulate_join

        def simulate_start(*args, **kwargs):

            window._worker = worker

        window.start_worker = Mock(
            side_effect=simulate_start
        )

        with self.assertRaisesRegex(
            RuntimeError,
            "event loop terminated"
        ):

            window.run(
                lambda reporter: None
            )

        worker.join.assert_called_once()

        window.root.destroy.assert_called_once()

        self.assertTrue(window._closed)



class TestProgressWindowIntegration(unittest.TestCase):

    """Verify real Tkinter and worker thread integration."""

    @classmethod
    def setUpClass(cls):

        # Skip graphical tests when no display is available.

        try:

            root = tk.Tk()

        except tk.TclError as error:

            raise unittest.SkipTest(
                f"Tkinter display unavailable: {error}"
            ) from error

        root.withdraw()

        root.destroy()

    def make_window(self, total, language="en"):

        window = ProgressWindow(
            total=total,
            language=language
        )

        self.addCleanup(window.close)

        return window

    def assert_closed(self, window):

        self.assertTrue(window._closed)

        self.assertIsNone(window._timer_id)

        self.assertIsNone(window._poll_id)

        self.assertIsNotNone(window._worker)

        self.assertFalse(
            window._worker.is_alive()
        )


    def test_cancel_button_disables_after_activation(self):
        """Disable the cancellation button after its activation."""

        window = self.make_window(total=3)

        self.assertTrue(window.cancel_button._enabled)

        self.assertFalse(
            window.reporter.cancellation_requested
        )

        # Activate the button through its keyboard handler.

        window.cancel_button._on_key(None)

        self.assertTrue(
            window.reporter.cancellation_requested
        )

        self.assertFalse(window.cancel_button._enabled)

        self.assertEqual(
            window.state.stage,
            "cancelling"
        )

        self.assertEqual(
            window.stage_var.get(),
            PROGRESS_TRANSLATIONS["en"]["cancelling"]
        )


    def test_cancelling_message_survives_progress_updates(self):
        """Preserve the cancellation message during progress updates."""

        for language in ("en", "es"):

            with self.subTest(language=language):

                window = self.make_window(
                    total=3,
                    language=language
                )

                window.start_score("score.musicxml")

                window.request_cancel()

                for stage in (
                    "calculating_information",
                    "calculating_ink",
                    "recording_results"
                ):

                    window.set_stage(stage)

                    self.assertEqual(
                        window.stage_var.get(),
                        PROGRESS_TRANSLATIONS[language]["cancelling"]
                    )

                window.finish_score(True)

                self.assertEqual(
                    window.stage_var.get(),
                    PROGRESS_TRANSLATIONS[language]["cancelling"]
                )

                self.assertFalse(window.cancel_button._enabled)

                window.close()

    def test_real_worker_thread(self):
        """Execute processing outside the main graphical thread."""

        window = self.make_window(total=1)

        def worker(reporter):

            self.assertIsNot(
                current_thread(),
                main_thread()
            )

            reporter.start_score(
                "score.musicxml"
            )

            reporter.set_stage(
                "calculating_ink"
            )

            reporter.finish_score(True)

            return current_thread().name

        result = window.run(worker)

        self.assertEqual(
            result,
            "PyRIM-Worker"
        )

        self.assertEqual(
            window.state.processed,
            1
        )

        self.assertEqual(
            window.state.stage,
            "completed"
        )

        self.assert_closed(window)

    def test_real_graphical_updates(self):
        """Synchronize Tkinter variables with actual processing events."""

        window = self.make_window(
            total=2,
            language="es"
        )

        snapshots = []

        original_refresh = window.refresh

        def capture_refresh():

            self.assertIs(
                current_thread(),
                main_thread()
            )

            original_refresh()

            snapshots.append({
                "filename": window.current_file_var.get(),
                "percentage": window.progress_var.get(),
                "processed": window.processed_var.get(),
                "failed": window.failed_var.get(),
                "remaining": window.remaining_var.get(),
                "stage": window.stage_var.get(),
            })

        window.refresh = capture_refresh

        def worker(reporter):

            reporter.start_score(
                "first.musicxml"
            )

            reporter.set_stage(
                "calculating_ink"
            )

            reporter.finish_score(True)

            reporter.start_score(
                "second.musicxml"
            )

            reporter.finish_score(True)

            return "result"

        result = window.run(worker)

        self.assertEqual(
            result,
            "result"
        )

        self.assertTrue(
            any(
                snapshot["filename"] == "first.musicxml"
                for snapshot in snapshots
            )
        )

        self.assertTrue(
            any(
                snapshot["percentage"] == 50.0
                for snapshot in snapshots
            )
        )

        self.assertTrue(
            any(
                snapshot["stage"]
                == PROGRESS_TRANSLATIONS["es"]["calculating_ink"]
                for snapshot in snapshots
            )
        )

        final_snapshot = snapshots[-1]

        self.assertEqual(
            final_snapshot["percentage"],
            100.0
        )

        self.assertEqual(
            final_snapshot["processed"],
            "2"
        )

        self.assertEqual(
            final_snapshot["failed"],
            "0"
        )

        self.assertEqual(
            final_snapshot["remaining"],
            "0"
        )

        self.assertEqual(
            final_snapshot["stage"],
            PROGRESS_TRANSLATIONS["es"]["completed"]
        )

        self.assert_closed(window)

    def test_real_partial_processing_failures(self):
        """Account for successful and unsuccessful scores."""

        window = self.make_window(total=3)

        def worker(reporter):

            outcomes = [
                True,
                False,
                True,
            ]

            for index, success in enumerate(outcomes):

                reporter.start_score(
                    f"score_{index}.musicxml"
                )

                reporter.finish_score(success)

            return ["first", "third"]

        result = window.run(worker)

        self.assertEqual(
            result,
            ["first", "third"]
        )

        self.assertEqual(window.state.processed, 2)
        self.assertEqual(window.state.failed, 1)
        self.assertEqual(window.state.remaining, 0)
        self.assertEqual(window.state.percentage, 100.0)
        self.assertEqual(window.state.stage, "completed")

        self.assert_closed(window)

    def test_real_fully_failed_corpus(self):
        """Complete processing when every score fails."""

        window = self.make_window(total=2)

        def worker(reporter):

            for index in range(2):

                reporter.start_score(
                    f"invalid_{index}.musicxml"
                )

                reporter.finish_score(False)

            return [], None

        result = window.run(worker)

        self.assertEqual(result, ([], None))

        self.assertEqual(window.state.processed, 0)
        self.assertEqual(window.state.failed, 2)
        self.assertEqual(window.state.remaining, 0)
        self.assertEqual(window.state.percentage, 100.0)
        self.assertEqual(window.state.stage, "no_results")

        self.assert_closed(window)

    def test_real_empty_corpus(self):
        """Complete a worker without any input scores."""

        window = self.make_window(total=0)

        def worker(reporter):

            reporter.set_stage("no_results")

            return [], None

        result = window.run(worker)

        self.assertEqual(result, ([], None))

        self.assertEqual(window.state.completed, 0)
        self.assertEqual(window.state.remaining, 0)
        self.assertEqual(window.state.percentage, 0.0)
        self.assertEqual(window.state.stage, "no_results")

        self.assert_closed(window)

    def test_real_worker_exception(self):
        """Propagate a real exception across threads."""

        window = self.make_window(total=1)

        original_error = ValueError(
            "Unexpected worker failure"
        )

        def worker(reporter):

            reporter.start_score(
                "unfinished.musicxml"
            )

            raise original_error

        with self.assertRaises(ValueError) as context:

            window.run(worker)

        self.assertIs(
            context.exception,
            original_error
        )

        self.assertEqual(
            window.state.stage,
            "error"
        )

        self.assert_closed(window)

    def test_consecutive_progress_windows(self):
        """Create and close multiple independent progress windows."""

        for index in range(3):

            with self.subTest(execution=index):

                window = self.make_window(total=1)

                def worker(reporter):

                    reporter.start_score(
                        "score.musicxml"
                    )

                    reporter.finish_score(True)

                    return index

                result = window.run(worker)

                self.assertEqual(result, index)

                self.assertEqual(
                    window.state.processed,
                    1
                )

                self.assert_closed(window)



if __name__ == "__main__":
    unittest.main()
