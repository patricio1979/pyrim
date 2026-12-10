"""PyRIM: Readability Index for Music.

Open-source software for evaluating the readability and notational
complexity of musical scores encoded in MusicXML.

The application extracts notation classes, computes five RIM indicators,
and performs corpus-relative analysis using principal component analysis
(PCA). It also provides an optional regression-tree analysis.
"""

# Standard library
import ast
import os
import sys
import tempfile
import tkinter as tk
import xml.etree.ElementTree as ET
import zipfile
from tkinter import filedialog

# PyRIM modules
from pyrim.gui.interface import gui, show_success, show_no_results
from pyrim.gui.progress import (
    ProgressWindow,
    ProcessingCancelled,
)
from pyrim.core.musicxml import gatherElts
from pyrim.core.notation import organize
from pyrim.core.mru import mru
from pyrim.indicators.probabilities import his_to_prob
from pyrim.indicators.entropy import entropies_normalized
from pyrim.indicators.fifths import histoFifths
from pyrim.analysis.pca import build_complexity_index
from pyrim.analysis.regression_tree import (
    build_regression_tree,
    save_regression_tree_image,
)
from pyrim.io.pixel_parsing import parse_pixels
from pyrim.io.csv_export import save_results_to_csv
from pyrim.resources.paths import resource_path
from pyrim import APP_VERSION

def process_corpus(
    directory,
    corpus_dir,
    *,
    partName,
    quarterDefaultSpeed,
    tactus,
    defaultDyn,
    classesToEval,
    fig,
    weights,
    dynWords,
    exprWords,
    repWords,
    alterWords,
    characters,
    tempo,
    use_original_page_size,
    page_width_mm,
    page_height_mm,
    staff_height_mm,
    rasterization_dpi,
    reporter=None,
):
    """Calculate the five RIM indicators for each score in the corpus."""

    results = []

    # Process each MusicXML score discovered in the selected corpus.
    for i in directory:

        previous_result_count = len(results)

        score_cancelled = False

        if reporter is not None:

            reporter.check_cancelled()

            reporter.start_score(i)

        try:

            # Initialize indicators and temporary values for each score.
            freeEnergy = 0
            te = 0
            bits_per_MRU = 0

            # Build the absolute path from the corpus-relative filename.
            file_path = os.path.join(corpus_dir, i)

            # Process compressed MusicXML (.mxl) archives.
            # Locate the score using META-INF/container.xml and the rootfile full-path.
            # Extract the referenced MusicXML document and parse its XML structure.
            if i.lower().endswith('.mxl'):
                print(f'Working on Piece: {i} (MXL file)')

                try:
                    with tempfile.TemporaryDirectory() as tmp_dir:

                        with zipfile.ZipFile(file_path, 'r') as zip_ref:

                            container_path = 'META-INF/container.xml'

                            if container_path not in zip_ref.namelist():
                                print(
                                    f"⚠️ Invalid MXL file: "
                                    f"{container_path} not found in {i}. Skipping."
                                )
                                continue

                            container_data = zip_ref.read(container_path)
                            container_root = ET.fromstring(container_data)

                            namespace = {
                                'c': 'urn:oasis:names:tc:opendocument:xmlns:container'
                            }

                            rootfile = container_root.find(
                                './/c:rootfile',
                                namespace
                            )

                            if rootfile is None:
                                rootfile = container_root.find('.//rootfile')

                            if rootfile is None:
                                print(
                                    f"⚠️ No rootfile found in {i}. Skipping."
                                )
                                continue

                            xml_name = rootfile.get('full-path')

                            if not xml_name:
                                print(
                                    f"⚠️ Rootfile has no full-path in {i}. Skipping."
                                )
                                continue

                            if xml_name not in zip_ref.namelist():
                                print(
                                    f"⚠️ Rootfile '{xml_name}' not found "
                                    f"inside {i}. Skipping."
                                )
                                continue

                            zip_ref.extract(xml_name, tmp_dir)

                            extracted_xml = os.path.join(
                                tmp_dir,
                                xml_name
                            )

                            tree = ET.parse(extracted_xml)
                            root = tree.getroot()

                except Exception as e:
                    print(f"❌ Failed to process MXL file {i}: {e}")
                    continue

            # Process the supported MusicXML input formats.
            # Compressed MXL archives have already been parsed above.
            # Parse uncompressed XML and MusicXML files directly.
            if i.lower().endswith(('.xml', '.musicxml', '.mxl')):

                if not i.lower().endswith('.mxl'):
                    try:
                        tree = ET.parse(file_path)
                        root = tree.getroot()

                    except (ET.ParseError, OSError) as e:
                        print(f"❌ Failed to parse {i}: {e}")
                        continue

                    print('Working on Piece: ', i)

                # Only score-partwise is currently supported
                if root.tag != 'score-partwise':
                    print(
                        f"⚠️ Unsupported MusicXML structure: {i} "
                        f"(root element: {root.tag}). Skipping."
                    )
                    continue

                # Extract score metadata and the selected MusicXML part.

                if reporter is not None:
                    reporter.set_stage("gathering_header")
                    reporter.check_cancelled()

                print('1. Gathering header information...')

                # Input: score XML, filename, instrument, rhythmic values,
                # default BPM, character definitions, and tempo definitions.
                elts = gatherElts(
                    root, i, partName, fig, quarterDefaultSpeed, characters, tempo
                )

                # Return structure:
                # 0: title
                # 1: number of staves
                # 2: score attributes
                # 3: metronome/tempo information
                # 4: divisions
                # 5: selected MusicXML part
                # 6: measure identifiers
                # 7: instrument/part identifier
                # 8: accent patterns

                # Extract the 19 notation classes and supplementary score data.

                if reporter is not None:
                    reporter.set_stage("organizing_notation")
                    reporter.check_cancelled()

                print('2. Extracting notation classes...')

                notationClasses = organize(
                    elts[5], elts[1], alterWords, dynWords, exprWords,
                    repWords, defaultDyn, elts[4], elts[6], elts[4], fig
                )

                # Return structure (21 elements):
                #  0: all_rhythm       1: all_pitch
                #  2: all_rInt         3: all_pInt
                #  4: all_alter        5: all_dynamic
                #  6: all_clefs        7: all_rest
                #  8: all_dot          9: all_tie
                # 10: all_slur        11: all_wedge
                # 12: all_agogExpr    13: all_artic
                # 14: all_ornam       15: all_barlines
                # 16: all_repeat      17: all_octave
                # 18: all_fermata     19: all_xy
                # 20: durations

                # Construct Metric Reading Units (MRUs) for the selected tactus level.

                if reporter is not None:
                    reporter.set_stage("calculating_mru")
                    reporter.check_cancelled()

                print('3. Building Metric Reading Units (MRUs)...')

                mruInfo = mru(
                    notationClasses[20],
                    elts[5],
                    elts[3],
                    tactus,
                    notationClasses[0][1],
                    elts[8]
                )

                # Return structure:
                # 0: total duration
                # 1: number of MRUs
                # 2: average MRU duration
                # 3: time signatures
                # 4: rhythmic events assigned to MRUs
                # 5: accent patterns

                # Calculate the Fifths indicator from MusicXML key signatures.

                if reporter is not None:
                    reporter.set_stage("calculating_fifths")
                    reporter.check_cancelled()

                print('4. Calculating the Fifths indicator...')

                histoK = histoFifths(
                    elts[2],
                    elts[6]
                )

                # Input:
                # elts[2]: score attributes
                # elts[6]: measure identifiers
                #
                # Return:
                # A list containing the measure-weighted Fifths indicator.

                # Calculate the weighted information contribution of each selected
                # notation class using progressive probability distributions.

                if reporter is not None:
                    reporter.set_stage("calculating_information")
                    reporter.check_cancelled()

                print('5. Calculating probability distributions and entropies...')

                mean_entropy_per_MRU = {}

                # Exclude the two supplementary structures (XY coordinates and durations).
                for j in range(len(notationClasses) - 2):

                    if classesToEval[j] == 'y':
                        htp = his_to_prob(
                            mruInfo[1],
                            notationClasses[j][1],
                            mruInfo[4]
                        )

                        etp = entropies_normalized(htp)

                        # Accumulate the weighted contribution to Bits per MRU.
                        bits_per_MRU += etp[3] * weights[notationClasses[j][0]]

                # 780 - quarter = 76.923076923076923
                # 1.360 - quarter = 44.117647058823529
                # 2000 - quarter = 30.0

                if reporter is not None:
                    reporter.set_stage("calculating_free_energy")
                    reporter.check_cancelled()

                reference_reading_time = 0

                match tactus:
                    case 0: # Basic
                        reference_reading_time = 2000
                    case 1: # Intermediate
                        reference_reading_time = 1360
                    case 2: # Expert
                        reference_reading_time = 780
                    case _:
                        raise ValueError(f"Invalid tactus level: {tactus}")

                # Calculate Free Energy from information load, tactus, and tempo.
                # For constant information load and tactus, faster tempo increases Free Energy.

                if mruInfo[1] <= 0 or mruInfo[2] <= 0:
                    raise ValueError("Invalid MRU count or duration for Free Energy.")

                # Reference tempo: quarter note = 60 BPM (1000 ms).
                reference_quarter_ms = 1000.0

                # Calculate the total score duration at the reference tempo.
                reference_total_ms = (
                    sum(notationClasses[20])
                    * 4.0
                    * reference_quarter_ms
                )

                # Recover the effective MRU count before rounding.
                effective_mru_count = mruInfo[0] / mruInfo[2]

                # Calculate the mean MRU duration at the reference tempo.
                reference_mru_ms = (
                    reference_total_ms / effective_mru_count
                )

                # Retrieve the actual mean MRU duration.
                actual_mru_ms = mruInfo[2]

                # Compute the tempo factor relative to the reference tempo.
                tempo_factor = reference_mru_ms / actual_mru_ms

                # Combine information load, reference reading time, and tempo.
                freeEnergy = (
                    bits_per_MRU
                    * (reference_mru_ms / reference_reading_time)
                    * tempo_factor
                )

                # Calculate Ink Amount through score rendering and pixel analysis.
                if reporter is not None:
                    reporter.set_stage("calculating_ink")
                    reporter.check_cancelled()

                print('6. Calculating Ink Amount...')

                pixels = parse_pixels(
                    i,
                    mruInfo[1],
                    corpus_dir,
                    elts[7],
                    use_original_page_size=use_original_page_size,
                    page_width_mm=page_width_mm,
                    page_height_mm=page_height_mm,
                    staff_height_mm=staff_height_mm,
                    rasterization_dpi=rasterization_dpi
                )

                # Store the five RIM indicators and score metadata.
                if reporter is not None:
                    reporter.set_stage("recording_results")
                    reporter.check_cancelled()

                print('7. Recording results...')

                results.append([
                    i,               # Corpus-relative filename.
                    mruInfo[1],      # MRU count.
                    pixels,          # Ink Amount.
                    histoK[0],       # Fifths.
                    bits_per_MRU,    # Bits per MRU.
                    freeEnergy,      # Free Energy.
                    elts[0],         # Score title.
                ])

        except ProcessingCancelled:

            score_cancelled = True

            raise

        except Exception as e:

            print(
                f"❌ Failed to analyze {i}: "
                f"{type(e).__name__}: {e}"
            )

            continue

        finally:

            if reporter is not None and not score_cancelled:

                success = len(results) > previous_result_count

                reporter.finish_score(success)

    if reporter is not None:
        reporter.check_cancelled()

    return results


def analyze_corpus(
    reporter,
    directory,
    corpus_dir,
    *,
    max_difficulty,
    **processing_parameters
):
    """Process musical scores and calculate corpus-relative complexity."""

    # Calculate the five RIM indicators for each score.

    results = process_corpus(
        directory,
        corpus_dir,
        reporter=reporter,
        **processing_parameters
    )

    if reporter is not None:
        reporter.check_cancelled()

    # Prevent PCA from running when no scores were processed.

    if not results:

        if reporter is not None:
            reporter.set_stage("no_results")

        return results, None

    # Calculate the corpus-relative complexity index using PCA.

    if reporter is not None:
        reporter.set_stage("calculating_pca")

    oper = build_complexity_index(results)

    if reporter is not None:
        reporter.check_cancelled()

    # Associate PCA rankings and PC1 scores with their source files.
    # Use corpus-relative filenames to preserve the correct correspondence.

    pca_by_filename = {
        str(filename): (rank, pc1)
        for rank, filename, _, pc1 in oper[2]
    }

    for result in results:

        filename = str(result[0])

        if filename in pca_by_filename:

            rank, pc1 = pca_by_filename[filename]

            result.extend([rank, pc1])

    # Sort scores by PC1 in ascending order (lowest to highest).
    # Column 8 contains the PC1 score associated with each file.
    # Preserve reverse=False as the intended display order.

    results.sort(
        key=lambda row: row[8],
        reverse=False,
    )

    # Map corpus-relative PC1 scores to configurable difficulty levels.

    if reporter is not None:
        reporter.check_cancelled()
        reporter.set_stage("mapping_difficulty")

    max_difficulty = int(max_difficulty)

    # Determine the observed range of PC1 scores.

    z_values = [float(row[8]) for row in results]

    z_min = min(z_values)
    z_max = max(z_values)

    for row in results:

        z = float(row[8])

        if z_max == z_min:

            # Assign the midpoint when all PC1 scores are identical.

            difficulty = (max_difficulty + 1) // 2

        else:

            # Map the relative PC1 position to an integer difficulty level.

            position = (z - z_min) / (z_max - z_min)

            difficulty = min(
                max_difficulty,
                1 + int(position * max_difficulty)
            )

        row.append(difficulty)

    # Return the processed scores and PCA metadata.

    if reporter is not None:
        reporter.check_cancelled()

    return results, oper


def main():
    """Run the PyRIM application."""
    # TEXT DEFINITIONS
    dynWords = open(resource_path('thesauri/thesaurusDynamics.txt'), 'r', encoding='utf-8')
    exprWords = open(resource_path('thesauri/thesaurusExpression.txt'), 'r', encoding='utf-8')
    repWords = open(resource_path('thesauri/thesaurusRepetition.txt'), 'r', encoding='utf-8')
    alterWords = open(resource_path('thesauri/thesaurusAccidentals.txt'), 'r', encoding='utf-8')
    with open(resource_path('thesauri/thesaurusCharacter.json'), encoding='utf-8') as f:
        data = f.read()
    characters = ast.literal_eval(data)

    with open(resource_path('thesauri/thesaurusTempo.json'), encoding='utf-8') as f:
        data = f.read()
    tempo = ast.literal_eval(data)

    # GLOBAL VARS and DICTIONARIES

    # Rhythm configurations
    fig = {
        'maxima': 8.0,
        'long': 4.0,
        'breve': 2.0,
        'whole': 1.0,
        'half': 0.5,
        'quarter': 0.25,
        'eighth': 0.125,
        '16th': 0.0625,
        '32nd': 0.03125,
        '64th': 0.015625,
        '128th': 0.0078125,
        '256th': 0.00390625,
        '512th': 0.001953125,
        '1024th': 0.0009765625,
    }

    # Intrinsic-complexity weights for the 19 notation classes (Epistemus, 2025).
    weights = {
        'rhythmPond': 0.136,
        'pitchPond': 0.122,
        'rhythmIntPond': 0.191,
        'pitchIntPond': 0.191,
        'accidentalPond': 0.187,
        'dynamicPond': 0.217,
        'clefPond': 0.134,
        'restPond': 0.156,
        'dotPond': 0.175,
        'tiePond': 0.182,
        'slurPond': 0.210,
        'wedgePond': 0.185,
        'agogExpressPond': 0.208,
        'articPond': 0.213,
        'ornamentPond': 0.214,
        'barlinePond': 0.162,
        'repetitionPond': 0.213,
        'octavePond': 0.171,
        'fermataPond': 0.196,
    }

    # Retrieve the thirteen configuration values returned by the GUI.
    # Return order:
    # 0: language
    # 1: corpus folder
    # 2: instrument / MusicXML part
    # 3: default tempo (BPM)
    # 4: tactus level
    # 5: rhythm-and-pitch-only mode
    # 6: regression-tree option
    # 7: maximum difficulty levels
    # 8: use original MusicXML page size
    # 9: page width (mm)
    # 10: page height (mm)
    # 11: staff height (mm)
    # 12: rasterization DPI
    previous_config = None

    while True:

        start = gui(previous_config)

        if start is None:
            print("Cancelled by user.")
            sys.exit(0)

        corpus_dir = start[1]

        directory = []

        for root, dirs, files in os.walk(corpus_dir):
            for file in files:
                if file.lower().endswith(('.xml', '.musicxml', '.mxl')):
                    directory.append(
                        os.path.relpath(
                            os.path.join(root, file),
                            corpus_dir
                        )
                    )

        directory.sort()

        # Analysis parameters provided by the GUI.
        partName = start[2]                  # Selected instrument or MusicXML part.
        quarterDefaultSpeed = int(start[3])  # Fallback quarter-note tempo in BPM.
        tactus = int(start[4]) - 1           # Internal levels: 0=pulse, 1=accents, 2=whole measure.
        defaultDyn = 'mp'                    # Default dynamic marking when unspecified.
        # Physical engraving and rasterization parameters.
        use_original_page_size = start[8]
        page_width_mm = start[9]
        page_height_mm = start[10]
        staff_height_mm = start[11]
        rasterization_dpi = start[12]


        # Select notation classes to include in the information calculation.
        if start[5]:
            # Evaluate only the Rhythm and Pitch notation classes.
            classesToEval = ['y', 'y'] + ['n'] * 17
        else:
            # Evaluate all 19 notation classes.
            classesToEval = ['y'] * 19

        # Process the corpus using a secondary worker thread.

        progress = ProgressWindow(
            total=len(directory),
            language=start[0]
        )

        try:
            results, oper = progress.run(
                analyze_corpus,
                directory,
                corpus_dir,
                max_difficulty=start[7],
                partName=partName,
                quarterDefaultSpeed=quarterDefaultSpeed,
                tactus=tactus,
                defaultDyn=defaultDyn,
                classesToEval=classesToEval,
                fig=fig,
                weights=weights,
                dynWords=dynWords,
                exprWords=exprWords,
                repWords=repWords,
                alterWords=alterWords,
                characters=characters,
                tempo=tempo,
                use_original_page_size=use_original_page_size,
                page_width_mm=page_width_mm,
                page_height_mm=page_height_mm,
                staff_height_mm=staff_height_mm,
                rasterization_dpi=rasterization_dpi,
            )

        except ProcessingCancelled:
            previous_config = start
            print("Processing cancelled by user.")
            continue

        break

    # Notify the user when corpus processing produces no results.

    if not results:

        print("❌ No files were processed. Nothing to save.")

        show_no_results(
            total_files=len(directory),
            language=start[0]
        )

        return

    # Prepare metadata for the CSV report.
    # Preserve the positional structure expected by save_results_to_csv().
    back = [
        start[0],                    # 0: Selected language.
        partName,                    # 1: Instrument / MusicXML part.
        corpus_dir,                  # 2: Corpus directory.
        tactus,                      # 3: Internal tactus level (0–2).
        'PyRIM corpusName.csv',      # 4: Output filename (updated after selection).
        oper[0],                     # 5: PCA component loadings.
        oper[1],                     # 6: Explained variance.
        APP_VERSION,             # 7: Application version.
        len(results),                # 8: Successfully processed scores.
        len(directory) - len(results),  # 9: Scores not processed.
    ]

    # Generate a regression tree when requested through the GUI.
    # The results include the corpus-relative difficulty levels.
    regressionData = None

    if start[6]:
        regressionData = build_regression_tree(
            results,
            min_leaves=int(start[7])
        )

    # Open the CSV save dialog after processing the corpus.
    if results:
        print(f"✅ Successfully processed {len(results)} files.")

        # Create and hide a temporary Tkinter root for the save dialog.
        rootDos = tk.Tk()
        rootDos.withdraw()

        try:
            # Request the destination and filename for the CSV report.
            chosen_file = filedialog.asksaveasfilename(
                title="PyRIM_assessment of [corpus-name]",
                defaultextension=".csv",
                filetypes=[
                    ("CSV Files", "*.csv"),
                    ("Text Files", "*.txt"),
                    ("All Files", "*.*"),
                ],
                initialfile="PyRIM_assessment of [corpus-name].csv",
            )

            if chosen_file:
                # Update the output path and export the assessment results.
                back[4] = chosen_file
                save_results_to_csv(back, results)

            else:
                # The user cancelled the save dialog.
                print("🟡 Save operation cancelled by user.")

        finally:
            # Always destroy the temporary Tkinter root.
            rootDos.destroy()

    else:
        print("❌ No files were processed. Nothing to save.")

    # Save the regression-tree visualization when requested.
    # The image is stored alongside the CSV report.
    if start[6] and results and chosen_file:
        tree_image_path = (
            os.path.splitext(chosen_file)[0]
            + "_regression_tree.png"
        )

        save_regression_tree_image(
            regressionData,
            tree_image_path,
            back[0],
        )

    # Display the success dialog after saving the results.
    if chosen_file:
        show_success(chosen_file, start[0])

if __name__ == "__main__":
    main()