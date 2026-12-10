
"""PyRIM graphical configuration interface.

The return contract of gui() contains thirteen configuration values:

(language, corpus_folder, instrument, default_bpm, tactus_level,
 rhythm_pitch_only, regression_tree, difficulty_levels,
 use_original_page_size, page_width_mm, page_height_mm,
 staff_height_mm, rasterization_dpi).

Physical page dimensions represent either the standardized page
size or the fallback dimensions when original MusicXML page sizes
are requested.

Cancellation (Exit or window close) returns None. The main script
may call show_success(chosen_file, language) after saving the results.
"""

import os
import sys
import tkinter as tk
from tkinter import filedialog, messagebox, ttk
from PIL import Image, ImageTk

from pyrim.resources.paths import resource_path
from pyrim import VERSION_LABEL
from pyrim.io.pixel_parsing import (
    DEFAULT_PAGE_WIDTH_MM,
    DEFAULT_PAGE_HEIGHT_MM,
    DEFAULT_STAFF_HEIGHT_MM,
    DEFAULT_RASTERIZATION_DPI,
    SUPPORTED_RASTERIZATION_DPI,
    STANDARD_PAGE_SIZES,
    calculate_engraving_dimensions,
)

TRANSLATIONS = {
    'en': {
        'window_title': 'PyRIM',
        'title': 'PyRIM',
        'subtitle': 'Readability Index for Music',
        'section_corpus': 'Corpus',
        'section_parameters': 'Analysis parameters',

        'section_engraving': 'Engraving Parameters',
        'page_layout': 'Page layout',
        'original_page_size': 'Use original MusicXML page size',
        'standard_page_size': 'Use standardized page size',
        'page_size': 'Page size',
        'fallback_page_size': 'Fallback page size',
        'page_width': 'Page width (mm)',
        'page_height': 'Page height (mm)',
        'staff_height': 'Staff height (mm)',
        'rasterization_dpi': 'Rasterization DPI',
        'page_size_names': {
            'letter': 'US Letter',
            'a4': 'A4',
            'music': 'Music',
            'legal': 'US Legal',
            'a3': 'A3',
            'custom': 'Custom',
        },
        'invalid_engraving': (
            'Enter valid engraving parameters within '
            'the supported physical and rasterization limits.'
        ),
        'load_folder': 'load',
        'corpus_folder_label': 'Select Corpus Folder',
        'no_folder': 'No Folder Selected',
        'instrument': 'Instrument / MusicXML part',
        'bpm_label': 'Default Tempo (1/4, BPM)',
        'tactus_label': 'Tactus Level',
        'difficulty_label': 'Maximum Difficulty Levels',
        'toggle_rp': 'Only evaluate Rhythm and Pitch',
        'toggle_regression': 'Generate Regression Tree',
        'process': 'generate index',
        'exit': 'Exit',
        'tactus_names': (
            ('Pulse', 'Beginners'),
            ('Accents', 'Intermediate'),
            ('Whole measure', 'Advanced'),
        ),
        'license': 'MIT License',
        'copyright': 'Copyright (c) 2026 PyRIM',
        'invalid_folder': 'Select a valid corpus folder.',
        'invalid_bpm': 'Enter a positive integer for BPM.',
        'invalid_difficulty': 'Enter an integer between 1 and 999.',
        'cancelled': 'Cancelled by user.',
        'success_title': 'Success!',
        'success_body': 'Files saved in:',
        'no_results_title': 'No results',
        'no_results_body': 'No scores were successfully processed.',
        'empty_corpus_body': 'No compatible MusicXML files were found.',
        'processed_files': 'Files processed',
        'failed_files': 'Files not processed',
        'total_files': 'Total files',
        'no_report': 'No assessment report was generated.',
        'confirm': 'OK',
    },
    'es': {
        'window_title': 'PyRIM',
        'title': 'PyRIM',
        'subtitle': 'Índice de Legibilidad Musical',
        'section_corpus': 'Corpus',
        'section_parameters': 'Parámetros de análisis',
        'section_engraving': 'Parámetros de estilo',
        'page_layout': 'Configuración de página',
        'original_page_size': 'Utilizar tamaño original del MusicXML',
        'standard_page_size': 'Utilizar tamaño de página definido',
        'page_size': 'Tamaño de página',
        'fallback_page_size': 'Tamaño de página por defecto',
        'page_width': 'Ancho de página (mm)',
        'page_height': 'Alto de página (mm)',
        'staff_height': 'Altura del pentagrama (mm)',
        'rasterization_dpi': 'Resolución (DPI)',
        'page_size_names': {
            'letter': 'Carta US',
            'a4': 'A4',
            'music': 'Música',
            'legal': 'Oficio US',
            'a3': 'A3',
            'custom': 'Personalizado',
        },
        'invalid_engraving': (
            'Introduce parámetros de grabado válidos dentro '
            'de los límites físicos y de rasterización admitidos.'
        ),
        'load_folder': 'carga',
        'corpus_folder_label': 'Cargar carpeta del corpus',
        'no_folder': 'Ninguna carpeta seleccionada',
        'instrument': 'Instrumento / parte en MusicXML',
        'bpm_label': 'Tempo por defecto (BPM, 1/4)',
        'tactus_label': 'Nivel de Tactus',
        'difficulty_label': 'Nivel máximo de dificultad',
        'toggle_rp': 'Sólo evaluar Ritmo y Altura',
        'toggle_regression': 'Genera Árbol de Regresión',
        'process': 'genera índice',
        'exit': 'Salir',
        'tactus_names': (
            ('Pulso', 'Principiantes'),
            ('Acentos', 'Intermedios'),
            ('Compás completo', 'Avanzados'),
        ),
        'license': 'Licencia MIT',
        'copyright': 'Copyright (c) 2026 PyRIM',
        'invalid_folder': 'Selecciona una carpeta válida del corpus.',
        'invalid_bpm': 'Introduce un número entero positivo para el BPM.',
        'invalid_difficulty': 'Introduce un número entero entre 1 y 999.',
        'cancelled': 'Cancelado por el usuario.',
        'success_title': '¡Éxito!',
        'success_body': 'Los archivos se guardaron en:',
        'no_results_title': 'Sin resultados',
        'no_results_body': 'No se pudo procesar ninguna partitura.',
        'empty_corpus_body': 'No se encontraron archivos MusicXML compatibles.',
        'processed_files': 'Archivos procesados',
        'failed_files': 'Archivos no procesados',
        'total_files': 'Total de archivos',
        'no_report': 'No se generó ningún informe de evaluación.',
        'confirm': 'Aceptar',
    },
}


PALETTE = {
    'background': '#FFFFFF',
    'card': '#EAF1F8',
    'text': '#162235',
    'secondary': '#606B78',
    'line': '#B9C7D8',
    'input': '#FFFFFF',
    'accent': '#0B4A93',
    'accent_light': '#E6F0FD',
    'disabled': '#C8CED7',
    'generate_active': '#165B3A',
}


FONT_FAMILY = 'Arial'


class FixedColorAction(tk.Canvas):
    """Canvas-rendered action control: avoids macOS native Button recoloring.

    The rendered rectangle has one fill per enabled state. Hovering and
    pressing never change its fill, and keyboard activation remains available.
    """

    def __init__(self, master, *, text, command, enabled=False,
                active_color='#165B3A', disabled_color='#C8CED7',
                text_color='#FFFFFF'):
        super().__init__(
            master, width=240, height=55, bg=master.cget('bg'),
            borderwidth=0, highlightthickness=0, relief='flat',
            cursor='hand2' if enabled else 'arrow', takefocus=1,
        )
        self._enabled = enabled
        self._command = command
        self._active_color = active_color
        self._disabled_color = disabled_color
        self._pressed = False
        self._face = self.create_rectangle(0, 0, 240, 55, outline='',
                                            fill=self._current_color())
        self._caption = self.create_text(
            120, 27.5, text=text, fill=text_color,
            font=(FONT_FAMILY, 15, 'bold'), anchor='center',
        )
        self.bind('<Configure>', self._on_resize)
        self.bind('<ButtonPress-1>', self._on_press)
        self.bind('<ButtonRelease-1>', self._on_release)
        self.bind('<KeyPress-space>', self._on_key)
        self.bind('<KeyPress-Return>', self._on_key)
        self.bind('<KeyPress-KP_Enter>', self._on_key)

    def _current_color(self):
        return self._active_color if self._enabled else self._disabled_color

    def _on_resize(self, event):
        self.coords(self._face, 0, 0, event.width, event.height)
        self.coords(self._caption, event.width / 2, event.height / 2)

    def set_enabled(self, enabled):
        self._enabled = bool(enabled)
        self._pressed = False
        self.itemconfigure(self._face, fill=self._current_color())
        self.configure(cursor='hand2' if self._enabled else 'arrow')

    def set_text(self, text):
        self.itemconfigure(self._caption, text=text)

    def _on_press(self, _event):
        if self._enabled:
            self.focus_set()
            self._pressed = True

    def _on_release(self, event):
        inside = 0 <= event.x < self.winfo_width() and 0 <= event.y < self.winfo_height()
        should_invoke = self._enabled and self._pressed and inside
        self._pressed = False
        if should_invoke:
            self._command()

    def _on_key(self, _event):
        if self._enabled:
            self._command()
        return 'break'

def _logo_path():
    """Locate the PyRIM logo using centralized resource resolution."""

    logo_path = resource_path("images/pyRIM_logo.png")

    return logo_path if os.path.isfile(logo_path) else None

def show_success(output_file, language='en'):
    """Show the saved-results location with the original PyRIM logo."""
    strings = TRANSLATIONS['es' if language == 'es' else 'en']
    destination = os.path.dirname(os.path.abspath(output_file))
    c = PALETTE

    dialog = tk.Tk()
    dialog.title(strings['success_title'])
    dialog.configure(bg=c['background'])
    dialog.resizable(False, False)

    sw, sh = dialog.winfo_screenwidth(), dialog.winfo_screenheight()
    width = min(530, max(320, sw - 70))
    height = min(335, max(260, sh - 100))
    dialog.geometry(
        f'{width}x{height}+{max(0, (sw-width)//2)}+{max(0, (sh-height)//2)}'
    )

    content = tk.Frame(dialog, bg=c['card'], padx=24, pady=14)
    content.pack(fill='both', expand=True, padx=14, pady=14)

    logo_file = _logo_path()
    if logo_file is not None:
        try:
            with Image.open(logo_file) as original:
                scale = min(105 / original.width, 105 / original.height)
                resized = original.resize(
                    (max(1, round(original.width * scale)),
                     max(1, round(original.height * scale))),
                    Image.Resampling.LANCZOS,
                )
                photo = ImageTk.PhotoImage(resized, master=dialog)
            logo_label = tk.Label(content, image=photo, bg=c['card'])
            logo_label.image = photo  # Keep the image alive for the dialog.
            logo_label.pack(pady=(0, 6))
        except (OSError, ValueError):
            pass

    tk.Label(
        content, text=strings['success_title'], bg=c['card'],
        fg='#000000', font=(FONT_FAMILY, 19, 'bold'),
    ).pack(pady=(0, 7))
    tk.Label(
        content, text=strings['success_body'], bg=c['card'],
        fg=c['text'], font=(FONT_FAMILY, 11),
    ).pack()
    tk.Label(
        content, text=destination, bg=c['card'], fg=c['secondary'],
        font=(FONT_FAMILY, 10), wraplength=max(250, width - 90),
        justify='center',
    ).pack(pady=(5, 10))

    ok_button = FixedColorAction(
        content,
        text='Aceptar' if language == 'es' else 'OK',
        command=dialog.destroy,
        enabled=True,
        active_color='#FFFFFF',
        text_color='#000000',
    )
    ok_button.configure(
        width=160,
        height=42,
        highlightthickness=1,
        highlightbackground='#162235',
    )
    ok_button.pack(side='bottom', pady=(8, 0))

    dialog.protocol('WM_DELETE_WINDOW', dialog.destroy)
    dialog.mainloop()


def show_no_results(total_files, language='en'):
    """Show a confirmation dialog when no scores were processed."""

    if type(total_files) is not int or total_files < 0:

        raise ValueError(
            "The total number of files must be a non-negative integer."
        )

    strings = TRANSLATIONS[
        'es' if language == 'es' else 'en'
    ]

    c = PALETTE

    # Select the appropriate message according to corpus contents.

    body = (
        strings['empty_corpus_body']
        if total_files == 0
        else strings['no_results_body']
    )

    # Create the confirmation window.

    dialog = tk.Tk()

    try:

        dialog.title(strings['no_results_title'])

        dialog.configure(bg=c['background'])

        dialog.resizable(False, False)

        content = tk.Frame(
            dialog,
            bg=c['card'],
            padx=24,
            pady=14
        )

        content.pack(
            fill='both',
            expand=True,
            padx=14,
            pady=14
        )

        # Display the original PyRIM logo.

        logo_file = _logo_path()

        if logo_file is not None:

            try:

                with Image.open(logo_file) as original:

                    scale = min(
                        105 / original.width,
                        105 / original.height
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
                        master=dialog
                    )

                logo_label = tk.Label(
                    content,
                    image=photo,
                    bg=c['card']
                )

                logo_label.image = photo

                logo_label.pack(pady=(0, 6))

            except (OSError, ValueError):

                pass

        # Display the result title.

        tk.Label(
            content,
            text=strings['no_results_title'],
            bg=c['card'],
            fg='#000000',
            font=(FONT_FAMILY, 19, 'bold')
        ).pack(pady=(0, 7))

        # Display the appropriate explanatory message.

        tk.Label(
            content,
            text=body,
            bg=c['card'],
            fg=c['text'],
            font=(FONT_FAMILY, 11),
            wraplength=410,
            justify='center'
        ).pack(pady=(0, 12))

        # Display processing statistics.

        statistics = tk.Frame(
            content,
            bg=c['card']
        )

        statistics.pack(
            fill='x',
            pady=(0, 12)
        )

        statistics.grid_columnconfigure(
            0,
            weight=1
        )

        counters = (
            (strings['processed_files'], 0),
            (strings['failed_files'], total_files),
            (strings['total_files'], total_files)
        )

        for row, (description, value) in enumerate(counters):

            tk.Label(
                statistics,
                text=description,
                bg=c['card'],
                fg=c['text'],
                font=(FONT_FAMILY, 11),
                anchor='w'
            ).grid(
                row=row,
                column=0,
                sticky='w',
                pady=3
            )

            tk.Label(
                statistics,
                text=str(value),
                bg=c['card'],
                fg='#000000',
                font=(FONT_FAMILY, 12, 'bold')
            ).grid(
                row=row,
                column=1,
                sticky='e',
                padx=(20, 0),
                pady=3
            )

        # Explain why no CSV report was generated.

        tk.Label(
            content,
            text=strings['no_report'],
            bg=c['card'],
            fg=c['secondary'],
            font=(FONT_FAMILY, 10),
            wraplength=410,
            justify='center'
        ).pack(pady=(0, 8))

        # Require explicit user confirmation.

        ok_button = FixedColorAction(
            content,
            text=strings['confirm'],
            command=dialog.quit,
            enabled=True,
            active_color='#FFFFFF',
            text_color='#000000'
        )

        ok_button.configure(
            width=160,
            height=42,
            highlightthickness=1,
            highlightbackground='#162235'
        )

        ok_button.pack(pady=(8, 0))

        # Center the window using its actual requested dimensions.

        dialog.update_idletasks()

        sw = dialog.winfo_screenwidth()

        sh = dialog.winfo_screenheight()

        width = max(
            530,
            dialog.winfo_reqwidth()
        )

        height = dialog.winfo_reqheight()

        x = max(0, (sw - width) // 2)

        y = max(0, (sh - height) // 2)

        dialog.geometry(
            f'{width}x{height}+{x}+{y}'
        )

        # Disable closure through the window manager.

        dialog.protocol(
            'WM_DELETE_WINDOW',
            lambda: None
        )

        dialog.bind(
            '<Return>',
            lambda _event: dialog.quit()
        )

        dialog.mainloop()

    finally:

        dialog.destroy()




def gui(previous_config=None):
    """Collect thirteen configuration values; return None on cancellation."""

    lang = previous_config[0] if previous_config is not None else 'en'

    selected_folder = (
        previous_config[1] if previous_config is not None else None
    )
    result = None
    c = PALETTE

    root = tk.Tk()
    root.title(TRANSLATIONS[lang]['window_title'])
    root.configure(bg=c['background'])

    sw, sh = root.winfo_screenwidth(), root.winfo_screenheight()
    # Start at the top, using the full available screen height.
    width = min(615, max(540, sw - 80))
    height = sh
    root.geometry(
        f'{width}x{height}+{max(0, (sw-width)//2)}+0'
    )
    root.minsize(min(540, width), min(300, height))
    root.resizable(True, True)

    style = ttk.Style(root)
    try:
        style.theme_use('clam')
    except tk.TclError:
        pass
    style.configure(
        'Numeric.TEntry',
        font=(FONT_FAMILY, 18, 'bold'),
        padding=(10, 8, 8, 8),
        fieldbackground='#FFFFFF',
        foreground=c['text'],
    )

    style.configure(
        'Instrument.TEntry',
        font=(FONT_FAMILY, 16),
        padding=(10, 8, 8, 8),
        fieldbackground='#FFFFFF',
        foreground=c['text'],
    )

    style.configure(
        'Input.TCombobox',
        padding=(10, 8, 8, 8),
        fieldbackground='#FFFFFF',
        foreground=c['text'],
        background='#FFFFFF',
        arrowcolor=c['text'],
    )

    style.map(
        'Input.TCombobox',
        fieldbackground=[
            ('disabled', c['background']),
            ('readonly', '#FFFFFF'),
        ],
        selectbackground=[
            ('readonly', '#FFFFFF'),
        ],
        selectforeground=[
            ('readonly', c['text']),
        ],
    )

    localized = {}

    def label(parent, text='', *, size=11, bold=False, color=None, bg=None,
              anchor='w', **kwargs):
        return tk.Label(
            parent,
            text=text,
            bg=bg if bg is not None else c['card'],
            fg=color or c['text'],
            font=(FONT_FAMILY, size, 'bold' if bold else 'normal'),
            anchor=anchor,
            **kwargs,
        )

    def localized_label(parent, key, **kwargs):
        widget = label(parent, TRANSLATIONS[lang][key], **kwargs)
        localized[key] = widget
        return widget

    def card(parent, key):
        outer = tk.Frame(parent, bg=c['line'], padx=1, pady=1)
        inner = tk.Frame(outer, bg=c['card'])
        inner.pack(fill='both', expand=True)
        heading = localized_label(inner, key, size=18, bold=True,
                                  bg=c['card'])
        heading.pack(anchor='w', padx=28, pady=(20, 8))
        content = tk.Frame(inner, bg=c['card'])
        content.pack(fill='both', expand=True, padx=28, pady=(0, 18))
        return outer, content

    def field_label(parent, key):
        return localized_label(parent, key, size=11, bold=True, bg=c['card'])

    def standard_entry(parent, value):
        entry = ttk.Entry(
            parent,
            style='Instrument.TEntry',
            font=(FONT_FAMILY, 16),
            justify='left',
        )
        entry.insert(0, value)
        return entry

    def numeric_entry(parent, value, validate):
        entry = ttk.Entry(
            parent,
            style='Numeric.TEntry',
            font=(FONT_FAMILY, 18, 'bold'),
            justify='left',
            validate='key',
            validatecommand=validate,
        )
        entry.insert(0, value)
        return entry


    def decimal_entry(parent, variable, validate):
        """Create a numeric entry for physical engraving parameters."""

        return ttk.Entry(
            parent,
            textvariable=variable,
            style='Numeric.TEntry',
            font=(FONT_FAMILY, 18, 'bold'),
            justify='left',
            validate='key',
            validatecommand=validate,
            width=8
        )

    def ascii_digits_only(value):
        return all('0' <= char <= '9' for char in value)

    digits_check = (root.register(ascii_digits_only), '%P')


    def ascii_decimal_only(value):
        """Allow ASCII digits and a single decimal separator."""

        if value.count('.') > 1:
            return False

        return all(
            '0' <= char <= '9' or char == '.'
            for char in value
        )

    decimal_check = (
        root.register(ascii_decimal_only),
        '%P'
    )

    # Keep the actions visible; scroll only the configuration above them.
    footer = tk.Frame(root, bg=c['background'])
    footer.pack(side='bottom', fill='x', padx=26, pady=(8, 12))

    scroll_frame = tk.Frame(root, bg=c['background'])
    scroll_frame.pack(side='top', fill='both', expand=True)
    canvas = tk.Canvas(
        scroll_frame, bg=c['background'], highlightthickness=0,
        borderwidth=0,
    )
    scrollbar = ttk.Scrollbar(scroll_frame, orient='vertical', command=canvas.yview)
    canvas.configure(yscrollcommand=scrollbar.set)
    scrollbar.pack(side='right', fill='y')
    canvas.pack(side='left', fill='both', expand=True)

    main = tk.Frame(canvas, bg=c['background'], padx=26, pady=20)
    canvas_window = canvas.create_window((0, 0), window=main, anchor='nw')
    main.grid_columnconfigure(0, weight=1)

    def update_scroll_region(_event=None):
        canvas.configure(scrollregion=canvas.bbox('all'))

    def resize_scroll_width(event):
        canvas.itemconfigure(canvas_window, width=event.width)
        update_scroll_region()

    main.bind('<Configure>', update_scroll_region)
    canvas.bind('<Configure>', resize_scroll_width)

    # Mouse wheel (Tk 8.6 / 9) and two-finger trackpad scrolling (Tk 9).
    # Keep the footer fixed and scroll only the configuration canvas.
    tk_major = int(str(root.tk.call('package', 'provide', 'Tk')).split('.')[0])

    def pointer_over_form():
        px, py = root.winfo_pointerx(), root.winfo_pointery()
        return (
            canvas.winfo_rootx() <= px < canvas.winfo_rootx() + canvas.winfo_width()
            and canvas.winfo_rooty() <= py < canvas.winfo_rooty() + canvas.winfo_height()
        )

    def scroll_pixels(pixels):
        # Canvas supports fractional positions, unlike integer-unit scrolling.
        region = canvas.bbox('all')
        if region is None:
            return
        content_height = region[3] - region[1]
        viewport_height = canvas.winfo_height()
        if content_height <= viewport_height:
            return
        current = canvas.yview()[0] * content_height
        target = max(0, min(current + pixels, content_height - viewport_height))
        canvas.yview_moveto(target / content_height)

    def scroll_form(event):
        if not pointer_over_form():
            return
        # Don't reinterpret horizontal/Shift scrolling as vertical scrolling.
        if getattr(event, 'state', 0) & 0x0001:
            return
        if getattr(event, 'num', None) == 4:
            pixels = -45
        elif getattr(event, 'num', None) == 5:
            pixels = 45
        else:
            delta = getattr(event, 'delta', 0)
            if not delta:
                return
            # macOS Tk 8.6 uses ±1; Tk 9 / Windows use ±120 per notch.
            divisor = 1 if sys.platform == 'darwin' and tk_major < 9 else 120
            pixels = -(delta / divisor) * 45
        scroll_pixels(pixels)
        return 'break'

    def scroll_trackpad(event):
        if not pointer_over_form():
            return
        # Tk 9 packs signed 16-bit horizontal/vertical deltas in event.delta.
        # Ignore the horizontal component: the form scrolls vertically only.
        vertical = int(event.delta) & 0xFFFF
        if vertical >= 0x8000:
            vertical -= 0x10000
        if vertical:
            scaling = float(root.tk.call('tk', 'scaling'))
            scroll_pixels(-vertical * scaling * 0.75)
        return 'break'

    root.bind_all('<MouseWheel>', scroll_form)
    root.bind_all('<Button-4>', scroll_form)
    root.bind_all('<Button-5>', scroll_form)
    if tk_major >= 9:
        root.bind_all('<TouchpadScroll>', scroll_trackpad)

    # Header
    header = tk.Frame(main, bg=c['background'])
    header.grid(row=0, column=0, sticky='ew')
    header.grid_columnconfigure(0, weight=1)
    header.grid_columnconfigure(1, weight=1)
    header.grid_columnconfigure(2, weight=1)

    brand_frame = tk.Frame(header, bg=c['background'])
    brand_frame.grid(row=0, column=0, sticky='w')
    title_widget = localized_label(
        brand_frame, 'title', size=38, bold=True,
        color=c['accent'], bg=c['background']
    )
    title_widget.pack(anchor='w')
    subtitle_widget = localized_label(
        brand_frame, 'subtitle', size=17,
        bg=c['background']
    )
    subtitle_widget.pack(anchor='w', pady=(0, 4))
    version_widget = label(
        brand_frame, VERSION_LABEL, size=11,
        color=c['secondary'], bg=c['background']
    )
    version_widget.pack(anchor='w')

    logo_frame = tk.Frame(header, bg=c['background'])
    logo_frame.grid(row=0, column=1)
    logo = _logo_path()
    if logo is not None:
        try:
            with Image.open(logo) as original:
                ratio = min(160 / original.width, 160 / original.height)
                resized = original.resize(
                    (
                        max(1, round(original.width * ratio)),
                        max(1, round(original.height * ratio)),
                    ),
                    Image.Resampling.LANCZOS,
                )
                photo = ImageTk.PhotoImage(resized)
            logo_label = tk.Label(logo_frame, image=photo, bg=c['background'])
            logo_label.image = photo
            logo_label.pack()
        except (OSError, ValueError):
            label(logo_frame, 'PyRIM', size=18, bold=True,
                  color=c['accent'], bg=c['background']).pack()
    else:
        label(logo_frame, 'PyRIM', size=18, bold=True,
              color=c['accent'], bg=c['background']).pack()

    language_bar = tk.Frame(header, bg=c['background'])
    language_bar.grid(row=0, column=2, sticky='ne')
    language_buttons = {}

    def set_language(code):
        nonlocal lang
        lang = code
        strings = TRANSLATIONS[code]
        root.title(strings['window_title'])
        for key, widget in localized.items():
            widget.configure(text=strings[key])
        load_button.configure(text=strings['load_folder'])
        toggle_rp.configure(text=strings['toggle_rp'])
        toggle_regression.configure(text=strings['toggle_regression'])
        exit_button.configure(text=strings['exit'])
        generate_button.set_text(strings['process'])
        refresh_engraving_language()
        if selected_folder is None:
            folder_var.set(strings['no_folder'])
        for idx, (_, _, name_label, detail_label, _) in enumerate(tactus_cards):
            name, detail = strings['tactus_names'][idx]
            name_label.configure(text=f'{idx + 1}. {name}')
            detail_label.configure(text=detail)
        for language_code, button in language_buttons.items():
            button.configure(
                font=(FONT_FAMILY, 16, 'bold' if code == language_code else 'normal'),
                fg=c['accent'] if code == language_code else c['secondary'],
            )

    for code in ('en', 'es'):
        button = tk.Button(
            language_bar,
            text='🇺🇸' if code == 'en' else '🇪🇸',
            command=lambda value=code: set_language(value),
            bg=c['background'],
            fg=c['secondary'],
            relief='flat',
            bd=0,
            font=(FONT_FAMILY, 16),
            padx=4,
            cursor='hand2',
        )
        button.pack(side='left')
        language_buttons[code] = button
        if code == 'en':
            label(language_bar, '·', size=15, color=c['secondary'],
                  bg=c['background'], anchor='center').pack(side='left', padx=4)

    divider = tk.Frame(main, bg=c['line'], height=2)
    divider.grid(row=1, column=0, sticky='ew', pady=(10, 18))

    # Corpus card
    corpus_outer, corpus = card(main, 'section_corpus')
    corpus_outer.grid(row=2, column=0, sticky='ew', pady=(0, 18))
    corpus.grid_columnconfigure(0, weight=1)

    field_label(corpus, 'corpus_folder_label').grid(
        row=0, column=0, columnspan=2, sticky='w', pady=(0, 8)
    )

    folder_var = tk.StringVar(
        root,
        value=(
            selected_folder
            if selected_folder is not None
            else TRANSLATIONS[lang]['no_folder']
        )
    )
    folder_frame = tk.Frame(
        corpus, bg=c['background'],
        highlightbackground=c['line'], highlightthickness=1,
        padx=14, pady=12,
    )
    folder_frame.grid(row=1, column=0, sticky='ew', padx=(0, 16))
    folder_display = label(
        folder_frame, '', size=14, bg=c['background'],
        color=c['secondary'], textvariable=folder_var
    )
    folder_display.pack(fill='x')

    def select_folder():
        nonlocal selected_folder
        chosen = filedialog.askdirectory(parent=root)
        if chosen and os.path.isdir(chosen):
            selected_folder = chosen
            folder_var.set(chosen)
            generate_button.set_enabled(True)

    load_button = tk.Button(
        corpus,
        text=TRANSLATIONS[lang]['load_folder'],
        command=select_folder,
        font=(FONT_FAMILY, 16, 'bold'),
        bg=c['card'],
        fg=c['text'],
        relief='solid',
        borderwidth=1,
        padx=26,
        pady=9,
        cursor='hand2',
    )
    load_button.grid(row=1, column=1, sticky='e')

    field_label(corpus, 'instrument').grid(row=2, column=0, columnspan=2,
                                           sticky='w', pady=(18, 8))
    instrument_entry = standard_entry(
        corpus,
        previous_config[2] if previous_config is not None else 'piano'
    )
    instrument_entry.grid(row=3, column=0, columnspan=2, sticky='ew', ipady=9)

    # Analysis parameters card
    params_outer, params = card(main, 'section_parameters')
    params_outer.grid(row=3, column=0, sticky='ew')
    params.grid_columnconfigure(0, weight=1)

    field_label(params, 'tactus_label').grid(row=0, column=0, sticky='w', pady=(0, 10))

    tactus_var = tk.IntVar(
        root,
        value=int(previous_config[4]) if previous_config is not None else 1
    )
    tactus_row = tk.Frame(params, bg=c['card'])
    tactus_row.grid(row=1, column=0, sticky='ew')
    tactus_cards = []
    fractions = ('(e.g. 1/4)', '(e.g. 2/4)', '(e.g. 4/4)')

    def refresh_tactus_cards(*_args):
        for idx, (container, radio, name_label, detail_label, fraction_label) in enumerate(tactus_cards):
            selected = tactus_var.get() == idx + 1
            bg = c['accent_light'] if selected else c['card']
            border = '#2F80FF' if selected else c['line']
            container.configure(bg=bg, highlightbackground=border)
            for child in (radio, name_label, detail_label, fraction_label):
                child.configure(bg=bg)

    for idx, fraction in enumerate(fractions):
        tactus_row.grid_columnconfigure(idx, weight=1, uniform='tactus')
        slot = tk.Frame(
            tactus_row,
            bg=c['card'],
            highlightbackground=c['line'],
            highlightthickness=1,
            padx=18,
            pady=14,
        )
        slot.grid(row=0, column=idx, sticky='nsew', padx=(0 if idx == 0 else 16, 0))
        radio = tk.Radiobutton(
            slot,
            variable=tactus_var,
            value=idx + 1,
            text='',
            bg=c['card'],
            activebackground=c['accent_light'],
            selectcolor=c['card'],
            indicatoron=True,
            relief='flat',
            borderwidth=0,
            highlightthickness=0,
            cursor='hand2',
        )
        radio.pack(anchor='w')
        name_label = label(slot, '', size=15, bold=True, bg=c['card'], anchor='center')
        name_label.pack(fill='x', pady=(0, 5))
        detail_label = label(slot, '', size=10, bg=c['card'],
                             color=c['secondary'], anchor='center')
        detail_label.pack(fill='x', pady=(0, 4))
        fraction_label = label(slot, fraction, size=9, bg=c['card'],
                               color=c['secondary'], anchor='center')
        fraction_label.pack(fill='x')
        tactus_cards.append((slot, radio, name_label, detail_label, fraction_label))

        for interactive in (slot, name_label, detail_label, fraction_label):
            interactive.bind('<Button-1>', lambda _event, index=idx: tactus_var.set(index + 1))

    tactus_var.trace_add('write', refresh_tactus_cards)

    # Stack tactus choices when the window is narrow; retain the
    # original three-column arrangement when the user expands it.
    compact_tactus_layout = None

    def arrange_tactus():
        nonlocal compact_tactus_layout
        compact = canvas.winfo_width() < 700
        if compact == compact_tactus_layout:
            return

        compact_tactus_layout = compact
        for idx, (slot, _, _, _, _) in enumerate(tactus_cards):
            if compact:
                slot.grid_configure(
                    row=idx, column=0, sticky='ew',
                    padx=0, pady=(0, 8),
                )
            else:
                slot.grid_configure(
                    row=0, column=idx, sticky='nsew',
                    padx=(0 if idx == 0 else 16, 0), pady=0,
                )

        for idx in range(3):
            tactus_row.grid_columnconfigure(
                idx,
                weight=1 if not compact or idx == 0 else 0,
                uniform='' if compact else 'tactus',
            )

        update_scroll_region()

    def on_canvas_resize(event):
        resize_scroll_width(event)
        arrange_tactus()

    canvas.bind('<Configure>', on_canvas_resize)

    numeric_row = tk.Frame(params, bg=c['card'])
    numeric_row.grid(row=2, column=0, sticky='ew', pady=(18, 0))
    numeric_row.grid_columnconfigure(0, weight=1, uniform='numeric')
    numeric_row.grid_columnconfigure(1, weight=1, uniform='numeric')

    bpm_group = tk.Frame(numeric_row, bg=c['card'])
    bpm_group.grid(row=0, column=0, sticky='ew', padx=(0, 22))
    field_label(bpm_group, 'bpm_label').pack(fill='x', pady=(0, 8))
    bpm_entry = numeric_entry(
        bpm_group,
        str(previous_config[3]) if previous_config is not None else '60',
        digits_check
    )
    bpm_entry.pack(fill='x', ipady=2)

    difficulty_group = tk.Frame(numeric_row, bg=c['card'])
    difficulty_group.grid(row=0, column=1, sticky='ew')
    field_label(difficulty_group, 'difficulty_label').pack(fill='x', pady=(0, 8))
    difficulty_entry = numeric_entry(
        difficulty_group,
        str(previous_config[7]) if previous_config is not None else '3',
        digits_check
    )
    difficulty_entry.pack(fill='x', ipady=2)

    inner_divider = tk.Frame(params, bg=c['line'], height=1)
    inner_divider.grid(row=3, column=0, sticky='ew', pady=(20, 16))

    only_rhythm_pitch = tk.BooleanVar(
        root,
        value=previous_config[5] if previous_config is not None else False
    )

    generate_regression = tk.BooleanVar(
        root,
        value=previous_config[6] if previous_config is not None else False
    )

    toggle_rp = tk.Checkbutton(
        params,
        variable=only_rhythm_pitch,
        text=TRANSLATIONS[lang]['toggle_rp'],
        bg=c['card'],
        fg=c['text'],
        activebackground=c['card'],
        selectcolor=c['card'],
        font=(FONT_FAMILY, 13),
        anchor='w',
        relief='flat',
        borderwidth=0,
        highlightthickness=0,
    )
    toggle_rp.grid(row=4, column=0, sticky='w', pady=(0, 10))

    toggle_regression = tk.Checkbutton(
        params,
        variable=generate_regression,
        text=TRANSLATIONS[lang]['toggle_regression'],
        bg=c['card'],
        fg=c['text'],
        activebackground=c['card'],
        selectcolor=c['card'],
        font=(FONT_FAMILY, 13),
        anchor='w',
        relief='flat',
        borderwidth=0,
        highlightthickness=0,
    )
    toggle_regression.grid(row=5, column=0, sticky='w')


    # --- Engraving configuration variables ---

    # Recover engraving settings from the previous configuration.

    initial_page_layout = 'standard'
    initial_page_size = 'letter'
    initial_page_width = DEFAULT_PAGE_WIDTH_MM
    initial_page_height = DEFAULT_PAGE_HEIGHT_MM
    initial_staff_height = DEFAULT_STAFF_HEIGHT_MM
    initial_dpi = DEFAULT_RASTERIZATION_DPI

    if previous_config is not None:

        initial_page_layout = (
            'original' if previous_config[8] else 'standard'
        )

        initial_page_width = previous_config[9]
        initial_page_height = previous_config[10]
        initial_staff_height = previous_config[11]
        initial_dpi = previous_config[12]

        # Recover the page format from its physical dimensions.

        initial_page_size = 'custom'

        for key, (width, height) in STANDARD_PAGE_SIZES.items():

            if (
                initial_page_width == width
                and initial_page_height == height
            ):

                initial_page_size = key

                break

    page_layout_var = tk.StringVar(
        root,
        value=initial_page_layout
    )

    page_size_var = tk.StringVar(
        root,
        value=initial_page_size
    )

    page_width_var = tk.StringVar(
        root,
        value=str(initial_page_width)
    )

    page_height_var = tk.StringVar(
        root,
        value=str(initial_page_height)
    )

    staff_height_var = tk.StringVar(
        root,
        value=str(initial_staff_height)
    )

    rasterization_dpi_var = tk.StringVar(
        root,
        value=str(initial_dpi)
    )


    # --- Engraving parameters card ---

    engraving_outer, engraving = card(
        main,
        'section_engraving'
    )

    engraving_outer.grid(
        row=4,
        column=0,
        sticky='ew',
        pady=(18, 0)
    )

    engraving.grid_columnconfigure(0, weight=1)

    # --- Page layout selection ---

    field_label(
        engraving,
        'page_layout'
    ).grid(
        row=0,
        column=0,
        sticky='w',
        pady=(0, 8)
    )

    page_layout_frame = tk.Frame(
        engraving,
        bg=c['card']
    )

    page_layout_frame.grid(
        row=1,
        column=0,
        sticky='ew'
    )

    original_page_radio = tk.Radiobutton(
        page_layout_frame,
        variable=page_layout_var,
        value='original',
        text=TRANSLATIONS[lang]['original_page_size'],
        bg=c['card'],
        fg=c['text'],
        activebackground=c['card'],
        selectcolor=c['card'],
        font=(FONT_FAMILY, 13),
        anchor='w',
        relief='flat',
        borderwidth=0,
        highlightthickness=0,
        cursor='hand2'
    )

    original_page_radio.pack(
        anchor='w',
        pady=(0, 6)
    )

    standardized_page_radio = tk.Radiobutton(
        page_layout_frame,
        variable=page_layout_var,
        value='standard',
        text=TRANSLATIONS[lang]['standard_page_size'],
        bg=c['card'],
        fg=c['text'],
        activebackground=c['card'],
        selectcolor=c['card'],
        font=(FONT_FAMILY, 13),
        anchor='w',
        relief='flat',
        borderwidth=0,
        highlightthickness=0,
        cursor='hand2'
    )

    standardized_page_radio.pack(anchor='w')

    # --- Standard and custom page formats ---

    page_size_label = field_label(
        engraving,
        'page_size'
    )

    page_size_label.grid(
        row=2,
        column=0,
        sticky='w',
        pady=(18, 8)
    )

    page_size_combo = ttk.Combobox(
        engraving,
        style='Input.TCombobox',
        state='readonly',
        font=(FONT_FAMILY, 13),
        justify='left',
        width=20,
        values=tuple(
            TRANSLATIONS[lang]['page_size_names'].values()
        )
    )

    page_size_combo.current(0)

    page_size_combo.grid(
        row=3,
        column=0,
        sticky='ew',
        ipady=2
    )

    # --- Physical page dimensions ---

    page_dimensions_row = tk.Frame(
        engraving,
        bg=c['card']
    )

    page_dimensions_row.grid(
        row=4,
        column=0,
        sticky='ew',
        pady=(18, 0)
    )

    page_dimensions_row.grid_columnconfigure(
        0,
        weight=1,
        uniform='page_dimensions'
    )

    page_dimensions_row.grid_columnconfigure(
        1,
        weight=1,
        uniform='page_dimensions'
    )

    page_width_group = tk.Frame(
        page_dimensions_row,
        bg=c['card']
    )

    page_width_group.grid(
        row=0,
        column=0,
        sticky='ew',
        padx=(0, 22)
    )

    field_label(
        page_width_group,
        'page_width'
    ).pack(
        fill='x',
        pady=(0, 8)
    )

    page_width_entry = decimal_entry(
        page_width_group,
        page_width_var,
        decimal_check
    )

    page_width_entry.pack(
        fill='x',
        ipady=2
    )

    page_width_entry.configure(
        state='disabled'
    )

    page_height_group = tk.Frame(
        page_dimensions_row,
        bg=c['card']
    )

    page_height_group.grid(
        row=0,
        column=1,
        sticky='ew'
    )

    field_label(
        page_height_group,
        'page_height'
    ).pack(
        fill='x',
        pady=(0, 8)
    )

    page_height_entry = decimal_entry(
        page_height_group,
        page_height_var,
        decimal_check
    )

    page_height_entry.pack(
        fill='x',
        ipady=2
    )

    page_height_entry.configure(
        state='disabled'
    )

    # --- Engraving and rasterization settings ---

    engraving_divider = tk.Frame(
        engraving,
        bg=c['line'],
        height=1
    )

    engraving_divider.grid(
        row=5,
        column=0,
        sticky='ew',
        pady=(20, 16)
    )

    field_label(
        engraving,
        'staff_height'
    ).grid(
        row=6,
        column=0,
        sticky='w',
        pady=(0, 8)
    )

    staff_height_entry = decimal_entry(
        engraving,
        staff_height_var,
        decimal_check
    )

    staff_height_entry.grid(
        row=7,
        column=0,
        sticky='ew',
        ipady=2
    )

    field_label(
        engraving,
        'rasterization_dpi'
    ).grid(
        row=8,
        column=0,
        sticky='w',
        pady=(18, 8)
    )

    rasterization_dpi_combo = ttk.Combobox(
        engraving,
        textvariable=rasterization_dpi_var,
        values=tuple(
            str(dpi)
            for dpi in SUPPORTED_RASTERIZATION_DPI
        ),
        style='Input.TCombobox',
        state='readonly',
        font=(FONT_FAMILY, 16, 'bold'),
        justify='left',
        width=8
    )

    rasterization_dpi_combo.grid(
        row=9,
        column=0,
        sticky='ew',
        ipady=2
    )


    # --- Dynamic engraving configuration ---

    page_size_keys = (
        *STANDARD_PAGE_SIZES.keys(),
        'custom'
    )

    def refresh_page_size_options():
        """Update localized page format names."""

        strings = TRANSLATIONS[lang]

        options = []

        for key in page_size_keys:

            name = strings['page_size_names'][key]

            if key in STANDARD_PAGE_SIZES:

                width, height = STANDARD_PAGE_SIZES[key]

                name = (
                    f'{name} '
                    f'({width:g} × {height:g} mm)'
                )

            options.append(name)

        page_size_combo.configure(
            values=tuple(options)
        )

        page_size_combo.current(
            page_size_keys.index(
                page_size_var.get()
            )
        )

    def refresh_page_dimensions():
        """Update page dimensions and their editable state."""

        selected_size = page_size_var.get()

        if selected_size == 'custom':

            page_width_entry.configure(
                state='normal'
            )

            page_height_entry.configure(
                state='normal'
            )

        else:

            width, height = (
                STANDARD_PAGE_SIZES[selected_size]
            )

            page_width_var.set(str(width))
            page_height_var.set(str(height))

            page_width_entry.configure(
                state='disabled'
            )

            page_height_entry.configure(
                state='disabled'
            )

    def on_page_size_selected(_event=None):
        """Synchronize the selected format with its internal key."""

        index = page_size_combo.current()

        if 0 <= index < len(page_size_keys):

            page_size_var.set(
                page_size_keys[index]
            )

            refresh_page_dimensions()

    def refresh_page_layout():
        """Update the page size label according to layout mode."""

        strings = TRANSLATIONS[lang]

        if page_layout_var.get() == 'original':

            page_size_label.configure(
                text=strings['fallback_page_size']
            )

        else:

            page_size_label.configure(
                text=strings['page_size']
            )

    def refresh_engraving_language():
        """Translate engraving controls without changing settings."""

        strings = TRANSLATIONS[lang]

        original_page_radio.configure(
            text=strings['original_page_size']
        )

        standardized_page_radio.configure(
            text=strings['standard_page_size']
        )

        refresh_page_size_options()
        refresh_page_layout()

    # --- Connect engraving control events ---

    page_size_combo.bind(
        '<<ComboboxSelected>>',
        on_page_size_selected
    )

    # Prevent scrolling from changing combobox selections.
    def scroll_over_combo(event):
        scroll_form(event)
        return 'break'

    def trackpad_over_combo(event):
        scroll_trackpad(event)
        return 'break'

    for combo in (page_size_combo, rasterization_dpi_combo):
        combo.bind('<MouseWheel>', scroll_over_combo)
        combo.bind('<Button-4>', scroll_over_combo)
        combo.bind('<Button-5>', scroll_over_combo)

        if tk_major >= 9:
            combo.bind('<TouchpadScroll>', trackpad_over_combo)

    original_page_radio.configure(
        command=refresh_page_layout
    )

    standardized_page_radio.configure(
        command=refresh_page_layout
    )

    # --- Initialize engraving controls ---

    refresh_page_size_options()
    refresh_page_dimensions()
    refresh_page_layout()

    footer.grid_columnconfigure(0, weight=1)

    footer_left = tk.Frame(footer, bg=c['background'])
    footer_left.grid(row=0, column=0, sticky='w')
    localized_label(
        footer_left, 'license', size=10, color=c['accent'], bg=c['background']
    ).pack(anchor='w')
    localized_label(
        footer_left, 'copyright', size=9, color=c['secondary'], bg=c['background']
    ).pack(anchor='w', pady=(4, 0))

    footer_right = tk.Frame(footer, bg=c['background'])
    footer_right.grid(row=0, column=1, sticky='e')

    def cancel():
        nonlocal result
        result = None
        messagebox.showinfo('PyRIM', TRANSLATIONS[lang]['cancelled'], parent=root)
        root.destroy()


    def validate_engraving_configuration():
        """Validate and return the selected engraving configuration."""

        use_original_page_size = (
            page_layout_var.get() == 'original'
        )

        page_width_mm = float(
            page_width_var.get()
        )

        page_height_mm = float(
            page_height_var.get()
        )

        staff_height_mm = float(
            staff_height_var.get()
        )

        rasterization_dpi = int(
            rasterization_dpi_var.get()
        )

        # Validate physical parameters and operational limits.

        calculate_engraving_dimensions(
            page_width_mm,
            page_height_mm,
            staff_height_mm,
            rasterization_dpi
        )

        return (
            use_original_page_size,
            page_width_mm,
            page_height_mm,
            staff_height_mm,
            rasterization_dpi
        )

    def process_and_close():
        nonlocal result
        strings = TRANSLATIONS[lang]

        if selected_folder is None or not os.path.isdir(selected_folder):
            messagebox.showerror(strings['corpus_folder_label'], strings['invalid_folder'], parent=root)
            return

        bpm = bpm_entry.get().strip()
        if not bpm or not ascii_digits_only(bpm):
            messagebox.showerror(strings['bpm_label'], strings['invalid_bpm'], parent=root)
            bpm_entry.focus_set()
            return
        try:
            if int(bpm) <= 0:
                raise ValueError
        except ValueError:
            messagebox.showerror(strings['bpm_label'], strings['invalid_bpm'], parent=root)
            bpm_entry.focus_set()
            return

        levels = difficulty_entry.get().strip()
        if not levels or not ascii_digits_only(levels):
            messagebox.showerror(strings['difficulty_label'], strings['invalid_difficulty'], parent=root)
            difficulty_entry.focus_set()
            return
        try:
            if not 1 <= int(levels) <= 999:
                raise ValueError
        except ValueError:
            messagebox.showerror(strings['difficulty_label'], strings['invalid_difficulty'], parent=root)
            difficulty_entry.focus_set()
            return


        # --- Validate engraving parameters ---

        try:

            engraving_configuration = (
                validate_engraving_configuration()
            )

        except (ValueError, OverflowError):

            messagebox.showerror(
                strings['section_engraving'],
                strings['invalid_engraving'],
                parent=root
            )

            canvas.yview_moveto(1.0)

            return


        result = (
            lang,
            selected_folder,
            instrument_entry.get().strip(),
            bpm,
            str(tactus_var.get()),
            bool(only_rhythm_pitch.get()),
            bool(generate_regression.get()),
            int(levels),
            *engraving_configuration,
        )

        root.destroy()

    exit_button = tk.Button(
        footer_right,
        text=TRANSLATIONS[lang]['exit'],
        command=cancel,
        font=(FONT_FAMILY, 15),
        fg=c['text'],
        bg=c['card'],
        relief='solid',
        borderwidth=1,
        padx=28,
        pady=10,
        cursor='hand2',
    )
    exit_button.pack(side='left', padx=(0, 14))

    generate_button = FixedColorAction(
        footer_right,
        text=TRANSLATIONS[lang]['process'],
        command=process_and_close,
        enabled=(
            selected_folder is not None
            and os.path.isdir(selected_folder)
        ),
        active_color=c['generate_active'],
        disabled_color=c['disabled'],
    )
    generate_button.pack(side='left')

    set_language(lang)
    refresh_tactus_cards()
    root.protocol('WM_DELETE_WINDOW', cancel)
    root.mainloop()
    return result


if __name__ == '__main__':
    values = gui()
    if values is None:
        print('Cancelled by user.')
    else:
        print(values)
