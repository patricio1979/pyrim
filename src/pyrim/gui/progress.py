
"""Progress monitoring for PyRIM corpus processing.

Maintain processing state independently of the graphical interface
and the musical analysis engine.
"""

import tkinter as tk

from tkinter import ttk
from dataclasses import dataclass, field
from time import monotonic

from queue import Queue, Empty
from threading import Thread, Event

from PIL import Image, ImageTk

from pyrim.gui.interface import (
    FONT_FAMILY,
    PALETTE,
    FixedColorAction,
    _logo_path,
)

# Progress window reference dimensions.

PROGRESS_WINDOW_MIN_WIDTH = 600

PROGRESS_WINDOW_MIN_HEIGHT = 560

PROGRESS_WINDOW_SCREEN_MARGIN = 80

PROGRESS_TRANSLATIONS = {
    "en": {
        "window_title": "PyRIM — Processing",
        "title": "Processing corpus",
        "score_counter": "Processing score {current} of {total}",
        "processed": "Processed",
        "failed": "Failed",
        "remaining": "Remaining",
        "elapsed_time": "Elapsed time",
        "initializing": "Initializing corpus analysis...",
        "processing": "Analyzing musical score...",
        "gathering_header": "Gathering header information...",
        "organizing_notation": "Organizing musical notation...",
        "calculating_mru": "Calculating MRU...",
        "calculating_information": "Calculating information content...",
        "calculating_fifths": "Calculating Fifths...",
        "calculating_free_energy": "Calculating Free Energy...",
        "calculating_ink": "Calculating Ink Amount...",
        "recording_results": "Recording results...",
        "corpus_completed": "Corpus processing completed.",
        "calculating_pca": "Calculating the Readability Index...",
        "mapping_difficulty": "Assigning difficulty levels...",
        "calculating_regression": "Building regression tree...",
        "completed": "Analysis completed.",
        "no_results": "No scores were successfully processed.",
        "cancel": "Cancel",
        "cancelling": "Cancelling...",
        "cancelled": "Analysis cancelled.",
        "error": "An unexpected processing error occurred.",
    },
    "es": {
        "window_title": "PyRIM — Procesamiento",
        "title": "Procesando corpus",
        "score_counter": "Procesando partitura {current} de {total}",
        "processed": "Procesados",
        "failed": "No procesados",
        "remaining": "Pendientes",
        "elapsed_time": "Tiempo transcurrido",
        "initializing": "Inicializando el análisis del corpus...",
        "processing": "Analizando partitura...",
        "gathering_header": "Recopilando información del encabezado...",
        "organizing_notation": "Organizando la notación musical...",
        "calculating_mru": "Calculando ULM...",
        "calculating_information": "Calculando contenido informativo...",
        "calculating_fifths": "Calculando quintas...",
        "calculating_free_energy": "Calculando energía libre...",
        "calculating_ink": "Calculando cantidad de tinta...",
        "recording_results": "Registrando resultados...",
        "corpus_completed": "Procesamiento del corpus concluido.",
        "calculating_pca": "Calculando el índice de legibilidad...",
        "mapping_difficulty": "Asignando niveles de dificultad...",
        "calculating_regression": "Construyendo árbol de regresión...",
        "completed": "Análisis concluido.",
        "no_results": "No se procesó correctamente ninguna partitura.",
        "cancel": "Cancelar",
        "cancelling": "Cancelando...",
        "cancelled": "Análisis cancelado.",
        "error": "Ocurrió un error inesperado durante el procesamiento.",
    },
}


# Valid processing stages independently of interface translations.

PROGRESS_STAGES = frozenset({
    "initializing",
    "processing",
    "gathering_header",
    "organizing_notation",
    "calculating_mru",
    "calculating_information",
    "calculating_fifths",
    "calculating_free_energy",
    "calculating_ink",
    "recording_results",
    "corpus_completed",
    "calculating_pca",
    "mapping_difficulty",
    "calculating_regression",
    "completed",
    "no_results",
    "error",
    "cancelling",
    "cancelled",
})


@dataclass
class ProgressState:
    """Represent the current state of corpus processing."""

    total: int

    processed: int = field(default=0, init=False)
    failed: int = field(default=0, init=False)

    current_file: str = field(default="", init=False)
    stage: str = field(default="initializing", init=False)

    started_at: float = field(
        default_factory=monotonic,
        init=False
    )

    def __post_init__(self):
        """Validate the total number of scores."""

        if type(self.total) is not int or self.total < 0:

            raise ValueError(
                "The total number of scores must be "
                "a non-negative integer."
            )

    @property
    def completed(self):
        """Return the total number of attempted scores."""

        return self.processed + self.failed

    @property
    def remaining(self):
        """Return the number of scores awaiting completion."""

        return self.total - self.completed

    @property
    def percentage(self):
        """Return the percentage of completed corpus processing."""

        if self.total == 0:

            return 0.0

        return 100.0 * self.completed / self.total

    @property
    def elapsed_seconds(self):
        """Return elapsed processing time in seconds."""

        return monotonic() - self.started_at

    @property
    def elapsed_formatted(self):
        """Return elapsed time formatted as HH:MM:SS."""

        elapsed = int(self.elapsed_seconds)

        hours, remainder = divmod(elapsed, 3600)

        minutes, seconds = divmod(remainder, 60)

        return f"{hours:02d}:{minutes:02d}:{seconds:02d}"

    def start_score(self, filename):
        """Register the beginning of an individual score analysis."""

        if self.current_file:

            raise RuntimeError(
                "A score is already being processed."
            )

        if self.completed >= self.total:

            raise RuntimeError(
                "All corpus scores have already been processed."
            )

        if not isinstance(filename, str) or not filename.strip():

            raise ValueError(
                "A valid score filename is required."
            )

        self.current_file = filename
        self.stage = "processing"

    def finish_score(self, success):
        """Register successful or unsuccessful score processing."""

        if type(success) is not bool:

            raise TypeError(
                "Score processing status must be a boolean."
            )

        if not self.current_file:

            raise RuntimeError(
                "No active score is being processed."
            )

        if success:

            self.processed += 1

        else:

            self.failed += 1

        self.current_file = ""

        if self.completed == self.total:

            self.stage = "corpus_completed"


    def set_stage(self, stage):
        """Update the current processing stage."""

        if not isinstance(stage, str) or stage not in PROGRESS_STAGES:

            raise ValueError(
                f"Unknown processing stage: {stage!r}"
            )

        self.stage = stage



    def validate_completion(self):
        """Verify the consistency of the final processing state."""

        if self.current_file:

            raise RuntimeError(
                "Corpus processing completed with an active score: "
                f"{self.current_file}"
            )

        if self.completed != self.total:

            raise RuntimeError(
                "Incomplete corpus processing: "
                f"{self.completed} of {self.total} "
                "scores were accounted for."
            )

        if self.remaining != 0:

            raise RuntimeError(
                "Corpus processing completed with "
                f"{self.remaining} remaining scores."
            )

        return True

class ProcessingCancelled(Exception):
    """Represent a user-requested cancellation of corpus processing."""

    pass

class ProgressReporter:
    """Publish processing events without accessing Tkinter."""

    def __init__(self, event_queue):

        self.event_queue = event_queue

        self._cancel_event = Event()

    @property
    def cancellation_requested(self):
        """Return whether corpus cancellation has been requested."""
        return self._cancel_event.is_set()

    def request_cancel(self):
        """Request cooperative cancellation of corpus processing."""
        self._cancel_event.set()

    def check_cancelled(self):
        """Interrupt processing at a safe cancellation checkpoint."""
        if self.cancellation_requested:
            raise ProcessingCancelled()

    def report_cancelled(self):
        """Report cooperative termination of the worker thread."""
        self.event_queue.put(
            ("cancelled", None)
        )

    def start_score(self, filename):
        """Report the beginning of score processing."""

        self.event_queue.put(
            ("start_score", filename)
        )

    def finish_score(self, success):
        """Report the outcome of score processing."""

        self.event_queue.put(
            ("finish_score", success)
        )

    def set_stage(self, stage):
        """Report a change in the processing stage."""

        self.event_queue.put(
            ("set_stage", stage)
        )

    def report_error(self, error):
        """Report an unexpected processing error."""

        self.event_queue.put(
            ("error", error)
        )

    def report_done(self, result):
        """Return the final result of the worker thread."""

        self.event_queue.put(
            ("done", result)
        )


class ProgressWindow:
    """Display corpus processing progress using Tkinter."""

    def __init__(self, total, language="en"):

        self.state = ProgressState(total)

        # Timer and window lifecycle control.
        self._timer_id = None
        self._closed = False

        # Thread communication and worker lifecycle.
        self.event_queue = Queue()

        self.reporter = ProgressReporter(
            self.event_queue
        )

        self._poll_id = None
        self._worker = None

        self._worker_done = False
        self._worker_result = None
        self._worker_error = None
        self._worker_cancelled = False

        self.language = language

        self.strings = PROGRESS_TRANSLATIONS[language]

        # Create the progress window.

        self.root = tk.Tk()
        self.root.withdraw()

        self.root.title(
            self.strings["window_title"]
        )

        self.root.configure(
            background=PALETTE["background"]
        )

        self.root.resizable(False, False)

        # Prevent accidental closure during processing.

        self.root.protocol(
            "WM_DELETE_WINDOW",
            lambda: None
        )

        # Initialize graphical variables.

        self.progress_var = tk.DoubleVar(
            master=self.root,
            value=0.0
        )

        self.percentage_var = tk.StringVar(
            master=self.root,
            value="0.0 %"
        )

        self.score_counter_var = tk.StringVar(
            master=self.root,
            value=""
        )

        self.current_file_var = tk.StringVar(
            master=self.root,
            value=""
        )

        self.processed_var = tk.StringVar(
            master=self.root,
            value="0"
        )

        self.failed_var = tk.StringVar(
            master=self.root,
            value="0"
        )

        self.remaining_var = tk.StringVar(
            master=self.root,
            value=str(total)
        )

        self.elapsed_var = tk.StringVar(
            master=self.root,
            value="00:00:00"
        )

        self.stage_var = tk.StringVar(
            master=self.root,
            value=self.strings["initializing"]
        )

        self._configure_styles()

        self._build_widgets()

        self.refresh()

        self._center_window()

        # Show the window only after completing its layout.
        self.root.deiconify()

        self._update_timer()

    def _configure_styles(self):
        """Configure the appearance of the progress bar."""

        style = ttk.Style(self.root)

        style.theme_use("clam")

        style.configure(
            "PyRIM.Horizontal.TProgressbar",
            background=PALETTE["generate_active"],
            troughcolor=PALETTE["disabled"],
            bordercolor=PALETTE["line"],
            lightcolor=PALETTE["generate_active"],
            darkcolor=PALETTE["generate_active"],
            thickness=18
        )

    def _build_widgets(self):
        """Construct the progress window widgets."""

        main = tk.Frame(
            self.root,
            background=PALETTE["background"],
            padx=24,
            pady=24
        )

        main.pack(
            fill="both",
            expand=True
        )


        # Application header.

        header = tk.Frame(
            main,
            background=PALETTE["background"]
        )

        header.pack(
            fill="x",
            pady=(0, 18)
        )

        # Application title.

        tk.Label(
            header,
            text="PyRIM",
            font=(FONT_FAMILY, 38, "bold"),
            foreground=PALETTE["accent"],
            background=PALETTE["background"]
        ).pack(
            side="left",
            anchor="w"
        )

        # Original PyRIM logo.

        logo_file = _logo_path()

        if logo_file is not None:

            try:

                with Image.open(logo_file) as original:

                    scale = min(
                        90 / original.width,
                        90 / original.height
                    )

                    resized = original.resize(
                        (
                            max(1, round(original.width * scale)),
                            max(1, round(original.height * scale))
                        ),
                        Image.Resampling.LANCZOS
                    )

                    photo = ImageTk.PhotoImage(
                        resized,
                        master=self.root
                    )

                logo_label = tk.Label(
                    header,
                    image=photo,
                    background=PALETTE["background"]
                )

                # Retain the image reference throughout
                # the lifetime of the progress window.

                logo_label.image = photo

                logo_label.pack(
                    side="right",
                    anchor="e"
                )

            except (OSError, ValueError, tk.TclError):

                # Continue without the logo if the image
                # cannot be loaded or displayed.

                pass




        # Main progress card.

        card = tk.Frame(
            main,
            background=PALETTE["card"],
            highlightbackground=PALETTE["line"],
            highlightthickness=1,
            padx=20,
            pady=20
        )

        card.pack(
            fill="both",
            expand=True
        )

        # Section title.

        tk.Label(
            card,
            text=self.strings["title"],
            font=(FONT_FAMILY, 20, "bold"),
            foreground=PALETTE["text"],
            background=PALETTE["card"]
        ).pack(
            anchor="w",
            pady=(0, 14)
        )

        # Current score counter.

        tk.Label(
            card,
            textvariable=self.score_counter_var,
            font=(FONT_FAMILY, 13),
            foreground=PALETTE["secondary"],
            background=PALETTE["card"]
        ).pack(
            anchor="w"
        )

        # Determinate progress bar.

        self.progress_bar = ttk.Progressbar(
            card,
            variable=self.progress_var,
            maximum=100,
            mode="determinate",
            style="PyRIM.Horizontal.TProgressbar"
        )

        self.progress_bar.pack(
            fill="x"
        )

        # Numeric percentage.

        tk.Label(
            card,
            textvariable=self.percentage_var,
            font=(FONT_FAMILY, 14, "bold"),
            foreground=PALETTE["text"],
            background=PALETTE["card"]
        ).pack(
            anchor="e",
            pady=(6, 14)
        )

        self._add_divider(card)

        # Processing counters.

        counters = tk.Frame(
            card,
            background=PALETTE["card"]
        )

        counters.pack(
            fill="x",
            pady=(14, 14)
        )

        counter_definitions = (
            (
                "processed",
                self.processed_var,
                PALETTE["generate_active"]
            ),
            (
                "failed",
                self.failed_var,
                PALETTE["text"]
            ),
            (
                "remaining",
                self.remaining_var,
                PALETTE["text"]
            ),
        )

        for column, (
            key,
            variable,
            foreground
        ) in enumerate(counter_definitions):

            counters.grid_columnconfigure(
                column,
                weight=1,
                uniform="counters"
            )

            self._add_counter(
                counters,
                column,
                self.strings[key],
                variable,
                foreground
            )

        self._add_divider(card)

        # Elapsed time.

        elapsed_row = tk.Frame(
            card,
            background=PALETTE["card"]
        )

        elapsed_row.pack(
            fill="x",
            pady=(14, 0)
        )

        tk.Label(
            elapsed_row,
            text=self.strings["elapsed_time"],
            font=(FONT_FAMILY, 13),
            foreground=PALETTE["secondary"],
            background=PALETTE["card"]
        ).pack(
            side="left"
        )

        tk.Label(
            elapsed_row,
            textvariable=self.elapsed_var,
            font=(FONT_FAMILY, 15, "bold"),
            foreground=PALETTE["text"],
            background=PALETTE["card"]
        ).pack(
            side="right"
        )

        # Current analysis stage.

        tk.Label(
            main,
            textvariable=self.stage_var,
            font=(FONT_FAMILY, 13),
            foreground=PALETTE["secondary"],
            background=PALETTE["background"],
            wraplength=480,
            justify="center"
        ).pack(
            fill="x",
            pady=(18, 0)
        )

        # Cancellation action.

        self.cancel_button = FixedColorAction(
            main,
            text=self.strings["cancel"],
            command=self.request_cancel,
            enabled=True,
            active_color="#A94442",
            disabled_color=PALETTE["disabled"],
            text_color="#FFFFFF"
        )

        self.cancel_button.pack(
            anchor="center",
            pady=(18, 0)
        )

    def _add_divider(self, parent):
        """Add a horizontal divider."""

        tk.Frame(
            parent,
            height=1,
            background=PALETTE["line"]
        ).pack(
            fill="x"
        )

    def _add_counter(
        self,
        parent,
        column,
        label,
        variable,
        foreground
    ):
        """Create a labeled numerical counter."""

        container = tk.Frame(
            parent,
            background=PALETTE["card"]
        )

        container.grid(
            row=0,
            column=column,
            sticky="nsew"
        )

        tk.Label(
            container,
            text=label,
            font=(FONT_FAMILY, 12),
            foreground=PALETTE["secondary"],
            background=PALETTE["card"]
        ).pack()

        tk.Label(
            container,
            textvariable=variable,
            font=(FONT_FAMILY, 30, "bold"),
            foreground=foreground,
            background=PALETTE["card"]
        ).pack(
            pady=(4, 0)
        )


    def _center_window(self):
        """Size and center the progress window within the screen."""

        self.root.update_idletasks()

        # Retrieve the available screen dimensions.

        screen_width = self.root.winfo_screenwidth()

        screen_height = self.root.winfo_screenheight()

        # Calculate the available space, preserving screen margins.

        available_width = max(
            1,
            screen_width - PROGRESS_WINDOW_SCREEN_MARGIN
        )

        available_height = max(
            1,
            screen_height - PROGRESS_WINDOW_SCREEN_MARGIN
        )

        # Combine the requested dimensions with the reference minimums.

        requested_width = max(
            PROGRESS_WINDOW_MIN_WIDTH,
            self.root.winfo_reqwidth()
        )

        requested_height = max(
            PROGRESS_WINDOW_MIN_HEIGHT,
            self.root.winfo_reqheight()
        )

        # Prevent the window from exceeding the available screen space.

        width = min(
            requested_width,
            available_width
        )

        height = min(
            requested_height,
            available_height
        )

        # Calculate centered screen coordinates.

        x = max(
            0,
            (screen_width - width) // 2
        )

        y = max(
            0,
            (screen_height - height) // 2
        )

        self.root.geometry(
            f"{width}x{height}+{x}+{y}"
        )



    def refresh(self):
        """Synchronize graphical variables with processing state."""

        self.progress_var.set(
            self.state.percentage
        )

        self.percentage_var.set(
            f"{self.state.percentage:.1f} %"
        )

        self.processed_var.set(
            str(self.state.processed)
        )

        self.failed_var.set(
            str(self.state.failed)
        )

        self.remaining_var.set(
            str(self.state.remaining)
        )

        self.current_file_var.set(
            self.state.current_file
        )

        self.elapsed_var.set(
            self.state.elapsed_formatted
        )

        if self.state.current_file:

            self.score_counter_var.set(
                self.strings["score_counter"].format(
                    current=self.state.completed + 1,
                    total=self.state.total
                )
            )

        elif self.state.total > 0 and self.state.remaining == 0:

            self.score_counter_var.set(
                self.strings["corpus_completed"]
            )

        else:

            self.score_counter_var.set("")

        if (
            self.reporter.cancellation_requested
            and not self._worker_done
        ):

            self.stage_var.set(
                self.strings["cancelling"]
            )

        else:

            self.stage_var.set(
                self.strings[self.state.stage]
            )

    def start_score(self, filename):
        """Register and display the beginning of a score analysis."""

        self.state.start_score(filename)

        self.refresh()

    def finish_score(self, success):
        """Register and display the outcome of a score analysis."""

        self.state.finish_score(success)

        self.refresh()


    def set_stage(self, stage):
        """Update the displayed processing stage."""

        self.state.set_stage(stage)

        self.refresh()


    def request_cancel(self):
        """Request cancellation without interrupting worker cleanup."""

        if self._closed or self._worker_done:

            return

        if self.reporter.cancellation_requested:

            return

        self.reporter.request_cancel()

        self.cancel_button.set_enabled(False)

        self.set_stage("cancelling")

    def close(self):
        """Stop scheduled callbacks and destroy the progress window."""

        if self._closed:

            return

        if (
            self._worker is not None
            and self._worker.is_alive()
        ):

            raise RuntimeError(
                "Cannot close the progress window "
                "while the worker is running."
            )

        self._closed = True

        cleanup_errors = []

        # Attempt every cleanup operation independently.

        for cleanup in (
            self._stop_timer,
            self._stop_polling,
            self.root.destroy,
        ):

            try:

                cleanup()

            except Exception as error:

                cleanup_errors.append(error)

        # Report cleanup failures without skipping other operations.

        if cleanup_errors:

            raise ExceptionGroup(
                "Progress window cleanup failed.",
                cleanup_errors
            )


    def start_worker(self, target, *args, **kwargs):
        """Execute a processing function in a secondary thread."""

        if self._closed:

            raise RuntimeError(
                "The progress window is already closed."
            )

        if self._worker is not None:

            raise RuntimeError(
                "A processing worker has already been started."
            )

        if not callable(target):

            raise TypeError(
                "The processing target must be callable."
            )

        # Isolate the reporter from the graphical interface.

        reporter = self.reporter

        def execute():

            try:

                result = target(
                    reporter,
                    *args,
                    **kwargs
                )

            except ProcessingCancelled:

                reporter.report_cancelled()

            except BaseException as error:

                reporter.report_error(error)

            else:

                reporter.report_done(result)

        # Create a non-daemon worker to protect ongoing processing.

        worker = Thread(
            target=execute,
            name="PyRIM-Worker",
            daemon=False
        )

        self._worker = worker

        try:

            worker.start()

        except BaseException:

            if worker.ident is None:
                self._worker = None

            raise

        self._poll_id = self.root.after(
            0,
            self._poll_events
        )




    def run(self, target, *args, **kwargs):
        """Run a processing function and return its final result."""

        if self._closed:

            raise RuntimeError(
                "The progress window is already closed."
            )

        if self._worker is not None:

            raise RuntimeError(
                "A processing worker has already been started."
            )

        primary_error = None

        try:

            self.start_worker(
                target,
                *args,
                **kwargs
            )

            self.root.mainloop()

            # Normal completion requires a terminated worker.

            if self._worker.is_alive():

                raise RuntimeError(
                    "The progress event loop terminated "
                    "while the worker was still running."
                )

            self._worker.join()

            # Propagate the original processing exception.

            if self._worker_error is not None:

                raise self._worker_error

            if not self._worker_done:

                raise RuntimeError(
                    "The processing worker terminated "
                    "without reporting a final result."
                )

            if self._worker_cancelled:

                raise ProcessingCancelled()

            return self._worker_result

        except BaseException as error:

            primary_error = error

            raise

        finally:

            try:

                # Do not destroy Tkinter resources while processing
                # remains active.

                if (
                    self._worker is not None
                    and self._worker.is_alive()
                ):

                    self._worker.join()

                self.close()

            except BaseException as cleanup_error:

                # Preserve the original exception if cleanup also fails.

                if primary_error is None:

                    raise

                primary_error.add_note(
                    f"Progress cleanup failed: {cleanup_error!r}"
                )


    def _register_worker_error(self, error):
        """Preserve the first critical processing error."""

        if not isinstance(error, BaseException):

            error = RuntimeError(
                f"Invalid worker exception: {error!r}"
            )

        # Preserve the original error if subsequent errors occur.

        if self._worker_error is None:

            self._worker_error = error

        # Display the error without interrupting queue polling.

        self.state.set_stage("error")

        try:

            self.refresh()

        except Exception:

            # A graphical update failure must not stop worker monitoring.

            pass



    def _poll_events(self):
        """Consume queued events exclusively in the Tkinter thread."""

        self._poll_id = None

        if self._closed:

            return

        if self._worker is None:

            return

        # Check worker termination before draining the event queue.
        # A terminated worker cannot publish additional events.

        worker_stopped = not self._worker.is_alive()

        queue_drained = False

        # Limit the number of events handled per cycle
        # to keep the graphical interface responsive.

        for _ in range(100):

            try:

                message = self.event_queue.get_nowait()

            except Empty:

                queue_drained = True

                break

            try:

                # Validate the event structure.

                if (
                    not isinstance(message, tuple)
                    or len(message) != 2
                ):

                    raise RuntimeError(
                        f"Invalid progress event: {message!r}"
                    )

                event, payload = message

                # Reject events received after a terminal event.

                if self._worker_done:

                    raise RuntimeError(
                        f"Unexpected event after worker completion: "
                        f"{event!r}"
                    )

                # Handle terminal events even after a protocol error.

                if event == "error":

                    self._worker_done = True

                    self._register_worker_error(payload)

                elif event == "cancelled":

                    self._worker_done = True

                    self._worker_cancelled = True

                    self.state.current_file = ""

                    self.set_stage("cancelled")

                elif event == "done":

                    self._worker_done = True

                    if self._worker_error is None:

                        self.state.validate_completion()

                        if self.reporter.cancellation_requested:

                            self._worker_cancelled = True

                            self.state.current_file = ""

                            self.set_stage("cancelled")

                        else:

                            self._worker_result = payload

                            if self.state.processed == 0:

                                self.set_stage("no_results")

                            else:

                                self.set_stage("completed")


                # Ignore further graphical updates after a critical error.

                elif self._worker_error is not None:

                    continue

                elif event == "start_score":

                    self.start_score(payload)

                elif event == "finish_score":

                    self.finish_score(payload)

                elif event == "set_stage":

                    self.set_stage(payload)

                else:

                    raise RuntimeError(
                        f"Unknown progress event: {event!r}"
                    )

            except Exception as error:

                self._register_worker_error(error)

        # Detect workers that terminate without a final event.
        # The queue must be fully drained before making this decision.

        if worker_stopped and queue_drained:

            if not self._worker_done:

                self._register_worker_error(
                    RuntimeError(
                        "The processing worker terminated "
                        "without reporting a final event."
                    )
                )

            self.root.quit()

            return

        # Continue monitoring until the worker has terminated
        # and all queued events have been consumed.

        self._poll_id = self.root.after(
            50,
            self._poll_events
        )


    def _stop_polling(self):
        """Cancel scheduled event queue polling."""

        if self._poll_id is not None:

            self.root.after_cancel(
                self._poll_id
            )

            self._poll_id = None


    def _update_timer(self):
        """Update elapsed time independently of processing events."""

        self._timer_id = None

        if self._closed:

            return

        self.elapsed_var.set(
            self.state.elapsed_formatted
        )

        self._timer_id = self.root.after(
            250,
            self._update_timer
        )

    def _stop_timer(self):
        """Cancel the scheduled timer callback."""

        if self._timer_id is not None:

            self.root.after_cancel(
                self._timer_id
            )

            self._timer_id = None