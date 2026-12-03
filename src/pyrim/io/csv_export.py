"""Export PyRIM analysis results and metadata to CSV files.

This module saves the five RIM indicators, PCA rankings, PC1 scores,
and mapped difficulty levels for each analyzed musical score.

The CSV output includes corpus information, instrument, tactus level,
application version, generation date, and processed and unprocessed
file counts.

PCA metadata include the first principal component coefficients
and its explained variance ratio.

Column headers and metadata labels are provided in English or
Spanish according to the selected application language.
"""

import csv
from datetime import datetime

# --- Export PyRIM analysis results to CSV ---

def save_results_to_csv(info, res):
    """Save RIM analysis results and metadata to a CSV file.

    The output includes corpus and application metadata,
    PCA information, and a table containing the results
    for each analyzed musical score.

    The results table contains ten columns:
        1. File name
        2. Title
        3. MRU
        4. Ink Amount
        5. Fifths
        6. Bits per MRU
        7. Free Energy
        8. PCA ranking
        9. Zscore
        10. Mapped difficulty levels

    Column headers and metadata labels are selected
    according to the application language.

    Args:
        info (list): Application settings and metadata,
            including language, instrument, corpus folder,
            tactus level, output filename, PCA coefficients,
            explained variance, application version,
            and optional file processing counts.
        res (list): Analysis results containing ten fields
            for each musical score.

    Returns:
        None: The results are written directly to the
            specified CSV file.
    """

    # --- Extract application and corpus metadata ---

    # Retrieve the CSV destination path.
    output_filename = info[4]

    # Retrieve the instrument and corpus folder.
    instrument = info[1]
    corpus_folder = info[2]

    # Convert the zero-based tactus index to its displayed level.
    tactus = info[3] + 1

    # --- Extract PCA metadata ---

    # Retrieve the PC1 coefficients and explained variance percentage.
    loadings = info[5]
    var_explained = info[6] * 100

    # --- Extract processing metadata ---

    # Retrieve the application version.
    app_version = info[7]

    # Retrieve file counts, preserving the existing fallback values.
    processed_files = info[8] if len(info) > 8 else len(res)
    unprocessed_files = info[9] if len(info) > 9 else 0

    # --- Generate the CSV timestamp ---

    # Record the local date and time of CSV generation.
    generation_date = datetime.now().strftime(
        "%Y-%m-%d %H:%M:%S"
    )

    # --- Configure CSV language and column headers ---

    # Select English labels when the application language is "en".
    if info[0].lower() == 'en':

        # Define the ten output columns in their original order.
        fieldnames = [
            'File name',
            'Title',
            'MRU',
            'Ink Amount',
            'Fifths',
            'Bits per MRU',
            'Free Energy',
            'PCA ranking',
            'Zscore',
            'difficulty levels'
        ]

        # --- Define English metadata labels ---

        # Preserve the labels for RIM and PCA metadata sections.
        meta_labels = {

            'rim_metadata':
                'RIM Metadata',

            'pca_metadata':
                'PCA Metadata',

            # --- Corpus and application metadata ---

            'corpus':
                'Corpus folder',

            'instrument':
                'Instrument',

            'tactus':
                'Tactus level',

            'loadings':
                'Loadings (MRU, Ink Amount, Fifths, Bits per MRU, Free Energy)',

            'variance':
                'Variance explained by PC1',

            'version':
                'App Version',

            'date':
                'Date',

            # --- File processing metadata ---

            'processed':
                'Files processed',

            'not_processed':
                'Files not processed',

            # --- Regression tree metadata labels ---

            'regression_metadata':
                'Regression Tree metadata',

            'feature_importance':
                'Feature Importance (MRU, Ink Amount, Fifths, Bits per MRU, Free Energy)',

            'tree_object':
                'Decision Tree Regressor'
        }

    else:

        # --- Define Spanish CSV column headers ---

        # Use Spanish labels for all other language codes.
        # Preserve the ten output columns in their original order.
        fieldnames = [
            'Nombre del archivo',
            'Título',
            'ULM',
            'Cantidad de Tinta',
            'Quintas',
            'Bits por ULM',
            'Energía Libre',
            'Orden PCA',
            'puntaje Z',
            'niveles de dificultad'
        ]

        # --- Define Spanish metadata labels ---

        # Preserve the labels for RIM and PCA metadata sections.
        meta_labels = {

            'rim_metadata':
                'Metadatos RIM',

            'pca_metadata':
                'Metadatos PCA',

            # --- Corpus and application metadata ---

            'corpus':
                'Carpeta del corpus',

            'instrument':
                'Instrumento',

            'tactus':
                'Nivel de Tactus',

            'loadings':
                'Pesos (ULM, Cantidad de Tinta, Quintas, Bits por ULM, Energía Libre)',

            'variance':
                'Varianza explicada por PC1',

            'version':
                'Versión de la aplicación',

            'date':
                'Fecha',

            # --- File processing metadata ---

            'processed':
                'Archivos procesados',

            'not_processed':
                'Archivos no procesados',

            # --- Regression tree metadata labels ---

            'regression_metadata':
                'Metadatos del árbol de regresión',

            'feature_importance':
                'Importancia de características (ULM, Cantidad de Tinta, Quintas, Bits por ULM, Energía Libre)',

            'tree_object':
                'Árbol de decisión por regresión'
        }

    # --- Open the CSV output file ---

    # Open the destination file in write mode using UTF-8 encoding.
    # Disable automatic newline translation for CSV compatibility.
    with open(
        output_filename,
        'w',
        newline='',
        encoding='utf-8'
    ) as csvfile:

        # Initialize the CSV writer for metadata and section headers.
        writer = csv.writer(csvfile)

        # --- Write RIM metadata ---

        # Write the RIM metadata section header.
        writer.writerow([
            meta_labels['rim_metadata']
        ])

        # --- Write corpus and application information ---

        # Record the source corpus folder.
        writer.writerow([
            meta_labels['corpus'],
            corpus_folder
        ])

        # Record the selected instrument.
        writer.writerow([
            meta_labels['instrument'],
            instrument
        ])

        # Record the selected tactus level.
        writer.writerow([
            meta_labels['tactus'],
            tactus
        ])

        # Record the PyRIM application version.
        writer.writerow([
            meta_labels['version'],
            app_version
        ])

        # Record the CSV generation date and time.
        writer.writerow([
            meta_labels['date'],
            generation_date
        ])

        # --- Write file processing counts ---

        # Record the number of successfully processed files.
        writer.writerow([
            meta_labels['processed'],
            processed_files
        ])

        # Record the number of files reported as unprocessed.
        writer.writerow([
            meta_labels['not_processed'],
            unprocessed_files
        ])

        # --- Write PCA metadata ---

        # Insert an empty row to separate the metadata sections.
        writer.writerow([])

        # Write the PCA metadata section header.
        writer.writerow([
            meta_labels['pca_metadata']
        ])

        # --- Format the PC1 coefficients ---

        # Format each coefficient to four decimal places
        # and store the values as a single string.
        loadings_str = (
            '[' +
            ', '.join(
                [f"{w:.4f}" for w in loadings]
            ) +
            ']'
        )

        # Write the PC1 coefficients in their original order.
        writer.writerow([
            meta_labels['loadings'],
            loadings_str
        ])

        # --- Write the explained variance ---

        # Display the explained variance as a percentage
        # with one decimal place.
        writer.writerow([
            meta_labels['variance'],
            f"{var_explained:.1f}%"
        ])

        # --- Initialize the main results table ---

        # Insert an empty row to separate PCA metadata from the results.
        writer.writerow([])

        # Initialize the dictionary-based CSV writer
        # using the column headers for the selected language.
        dict_writer = csv.DictWriter(
            csvfile,
            fieldnames=fieldnames
        )

        # Write the ten column headers in their original order.
        dict_writer.writeheader()

        # --- Write individual score results ---

        # Process each analyzed musical score in its existing order.
        for row in res:

            # Retrieve the filename of the current musical score.
            piece_filename = str(row[0])

            # --- Select the output language ---

            # Use English column labels when the language code is "en".
            if info[0].lower() == 'en':

                # --- Construct the English results record ---

                # Map each analysis result to its corresponding
                # English CSV column, preserving numerical precision.
                data_row = {

                    # --- Score identification ---

                    'File name':
                        row[0],

                    'Title':
                        row[6],

                    # --- RIM indicators ---

                    'MRU':
                        round(row[1], 3),

                    'Ink Amount':
                        round(row[2], 3),

                    'Fifths':
                        round(row[3], 3),

                    'Bits per MRU':
                        round(row[4], 3),

                    'Free Energy':
                        round(row[5], 3),

                    # --- PCA and mapped difficulty results ---

                    'PCA ranking':
                        row[7],

                    'Zscore':
                        round(row[8], 4),

                    'difficulty levels':
                        row[9]
                }

                # --- Write the English results record ---

                # Append the current score to the CSV results table.
                dict_writer.writerow(
                    data_row
                )

            else:

                # --- Construct the Spanish results record ---

                # Map each analysis result to its corresponding
                # Spanish CSV column, preserving numerical precision.
                data_row = {

                    # --- Score identification ---

                    'Nombre del archivo':
                        row[0],

                    'Título':
                        row[6],

                    # --- RIM indicators ---

                    'ULM':
                        round(row[1], 3),

                    'Cantidad de Tinta':
                        round(row[2], 3),

                    'Quintas':
                        round(row[3], 3),

                    'Bits por ULM':
                        round(row[4], 3),

                    'Energía Libre':
                        round(row[5], 3),

                    # --- PCA and mapped difficulty results ---

                    'Orden PCA':
                        row[7],

                    'puntaje Z':
                        round(row[8], 4),

                    'niveles de dificultad':
                        row[9]
                }

                # --- Write the Spanish results record ---

                # Append the current score to the CSV results table.
                dict_writer.writerow(
                    data_row
                )