"""Extract notation classes from MusicXML scores.

This module processes musical events and constructs the
internal data structures required by the RIM indicators.

The organize() function preserves its 21-element output
contract with the rest of PyRIM.
"""


import math
import re
from collections import defaultdict

# --- Helper functions ---

def group_by_third_then_first(data):
    """Group first-field values by the third field, sorting group keys.

    Args:
        data (list): Sequence of records containing at least three fields.

    Returns:
        list: Groups of first-field values ordered by their third-field keys.
    """
    grouped = defaultdict(list)

    for item in data:
        grouped[item[2]].append(item[0])

    return [grouped[key] for key in sorted(grouped)]

def word_in_rules(word, rule_text):
    """Search for a complete word in the notation-rule definitions.

    Args:
        word (str): Term to search for.
        rule_text (str): Text containing the notation rules.

    Returns:
        re.Match or None: Match object if the term is found,
        or None if no match exists.
    """
    return re.search(
        r'\b' + re.escape(word.lower()) + r'\b',
        rule_text,
        re.MULTILINE
    )

# --- Main MusicXML notation extraction function ---

def organize(
    focus_part,
    n_staves,
    alteration_file,
    dynamics_file,
    expression_file,
    repeat_file,
    default_dynamic,
    divisions,
    meas_num_list,
    divs,
    rhFig,
):
    """Extract notation classes and supplementary MusicXML data.

    Args:
        focus_part: Selected MusicXML part element.
        n_staves (int): Number of staves in the selected part.
        alteration_file: File containing alteration terms.
        dynamics_file: File containing dynamic terms.
        expression_file: File containing agogic and expression terms.
        repeat_file: File containing repetition terms.
        default_dynamic (str): Initial dynamic marking.
        divisions (float): Duration conversion factor.
        meas_num_list (list): Measure indices.
        divs (float): Duration conversion factor used for measure totals.
        rhFig (dict): Rhythmic figure durations.

    Returns:
        tuple: Nineteen notation classes, XY coordinates, and
        measure durations, preserving the 21-element output order.
    """
    # --- Initialize processing state ---

    staff = 0
    voice = 0
    hide = ''

    # --- Load notation-rule definitions ---

    for file in (
        alteration_file,
        dynamics_file,
        expression_file,
        repeat_file
    ):
        file.seek(0)

    alterW = alteration_file.read()
    dynW = dynamics_file.read()
    exprW = expression_file.read()
    repeatW = repeat_file.read()

    # --- Initialize notation-related state ---

    PITCH_CLASS_MIDI = {
        'C': 0, 'D': 2, 'E': 4, 'F': 5,
        'G': 7, 'A': 9, 'B': 11
    }

    ornament = ''
    alter = ''
    in_slur = [['0' for _ in range(4)] for __ in range(n_staves)]

    dyn = default_dynamic
    dynBool = False

    wedge = '0'
    wedgy = False

    ae = 'none'
    octaveLine = '0'
    octavyLine = False

    # Track repeat signs and repeat-box state.
    in_repeat_box = False
    repeat_box_id = 0
    pending_repeat_sign = ''

    # Track clef changes independently for each staff.
    has_new_clef = [False] * n_staves
    current_clef = [''] * n_staves

    # Track previous pitches independently for each staff and voice.
    prev_pitch = [[None for _ in range(4)] for __ in range(n_staves)]

    # Initialize note counters for four voices per staff.
    accum = [[0] * 4 for _ in range(n_staves)]

    # --- Initialize notation-class containers ---

    all_rhythm = [[[] for x in range(4)] for y in range(n_staves)]
    all_pitch = [[[] for x in range(4)] for y in range(n_staves)]
    all_alter = [[[] for x in range(4)] for y in range(n_staves)]
    all_dot = [[[] for x in range(4)] for y in range(n_staves)]
    all_ornam = [[[] for x in range(4)] for y in range(n_staves)]
    all_rest = [[[] for x in range(4)] for y in range(n_staves)]
    all_tie = [[[] for x in range(4)] for y in range(n_staves)]
    all_fermata = [[[] for x in range(4)] for y in range(n_staves)]
    all_artic = [[[] for x in range(4)] for y in range(n_staves)]
    all_slur = [[[] for x in range(4)] for y in range(n_staves)]
    all_dynamic = [[[] for x in range(4)] for y in range(n_staves)]
    all_wedge = [[[] for x in range(4)] for y in range(n_staves)]
    all_agogExpr = [[[] for x in range(4)] for y in range(n_staves)]
    all_octave = [[[] for x in range(4)] for y in range(n_staves)]
    all_barlines = [[[] for x in range(4)] for y in range(n_staves)]
    all_repeat = [[[] for x in range(4)] for y in range(n_staves)]
    all_clefs = [[[] for x in range(4)] for y in range(n_staves)]
    all_pInt = [[[] for x in range(4)] for y in range(n_staves)]
    all_xy = [[[] for x in range(4)] for y in range(n_staves)]

    # Initialize total durations for each measure.
    durations = [0.0] * len(meas_num_list)

    # --- Process MusicXML measures ---

    for idi, i in enumerate(focus_part):
        measNum = int(meas_num_list[idi])
        forward_anacruxis = False

        # Handle measures without notes that contain a forward element.
        # Preserve the current MuseScore 3.6 compatibility heuristic.
        if len(i.findall('note')) == 0 and i.find('forward'):
            durations[idi] = int(i.find('forward/duration').text) * divs

        # Process each element within the current measure.
        for idj, j in enumerate(i):

            # --- Extract musical directions ---
            if j.tag == 'direction':
                for child in j:
                    if child.tag != 'direction-type':
                        continue

                    for elem in child:
                        tag = elem.tag

                        # Extract text-based musical instructions.
                        if tag == 'words' and elem.text:
                            raw_text = elem.text.strip()
                            clean_text = re.sub(
                                r'<[^>]+>', '', raw_text
                            )

                            for word in clean_text.split():
                                word_lower = word.strip('.:,;()').lower()

                                # Alteration terms.
                                if word_in_rules(word_lower, alterW):
                                    alter = word_lower

                                # Dynamic indications.
                                if word_in_rules(word_lower, dynW):
                                    dyn = word_lower
                                    dynBool = True

                                # Agogic and expression terms.
                                if word_in_rules(word_lower, exprW):
                                    ae = word_lower

                                # Text-based repetition signs.
                                if word_in_rules(word_lower, repeatW):
                                    pending_repeat_sign = (
                                        pending_repeat_sign + word_lower
                                    )

                        # Extract explicit dynamic markings.
                        elif tag == 'dynamics':
                            for dyn_elem in elem:
                                dyn = dyn_elem.tag
                                dynBool = True

                        # Track crescendo and diminuendo wedges.
                        elif tag == 'wedge':
                            wedge_type = elem.get('type')

                            if wedge_type != 'stop':
                                wedge = wedge_type
                                wedgy = True
                            else:
                                wedgy = False

                        # Track octave-shift indications.
                        elif tag == 'octave-shift':
                            shift_type = elem.get('type')
                            size = elem.get('size', '8')
                            number = elem.get('number', '1')

                            if shift_type != 'stop':
                                octaveLine = f"{shift_type}_{size}_{number}"
                                octavyLine = True
                            else:
                                octavyLine = False

                        # Record explicit coda and segno symbols.
                        elif tag == 'coda':
                            pending_repeat_sign += 'coda_'

                        elif tag == 'segno':
                            pending_repeat_sign += 'segno_'

            # --- Process forward elements ---

            # Track temporal displacement and possible repeat indications.
            # Preserve the current compatibility heuristics.
            if j.tag == 'forward':
                duration = float(j.find('duration').text) * divisions
                is_repeat_element = False

                # Case 1: Detect an explicit measure-repeat indication.
                measure_repeat_elem = j.find(
                    'attributes/measure-style/measure-repeat'
                )

                if (
                    measure_repeat_elem is not None
                    and measure_repeat_elem.get('type') == 'start'
                ):
                    pending_repeat_sign += 'measureRepeat_'
                    is_repeat_element = True

                # Case 2: Detect an explicit beat-repeat indication.
                beat_repeat_elem = j.find(
                    'attributes/measure-style/beat-repeat'
                )

                if (
                    beat_repeat_elem is not None
                    and beat_repeat_elem.get('type') == 'start'
                ):
                    pending_repeat_sign += 'beatRepeat_'
                    is_repeat_element = True

                # Case 3: Apply the existing MuseScore 3.6 heuristic
                # for measures without notes or explicit repeat markers.
                if (
                    len(i.findall('note')) == 0
                    and i.find('attributes/measure-style/measure-repeat') is None
                    and i.find('attributes/measure-style/beat-repeat') is None
                ):
                    pending_repeat_sign += 'measureRepeat_'
                    is_repeat_element = True

                # Record the detected repetition in the first staff and voice.
                if is_repeat_element:
                    target_staff = 0

                    all_repeat[target_staff][0].append(
                        ['noNote', pending_repeat_sign.rstrip('_'), measNum]
                    )

            # --- Process MusicXML attributes ---

            if j.tag == 'attributes':

                # Extract explicit measure-repeat and beat-repeat signs.
                for style in j.findall('measure-style'):
                    staff_number = style.get('number')

                    # Apply the indication to the specified staff,
                    # or to all staves when no staff number is provided.
                    target_staves = (
                        [int(staff_number) - 1]
                        if staff_number
                        else range(n_staves)
                    )

                    for tag, repeat_name in (
                        ('measure-repeat', 'measureRepeat'),
                        ('beat-repeat', 'beatRepeat')
                    ):
                        repeat_elem = style.find(tag)

                        if (
                            repeat_elem is not None
                            and repeat_elem.get('type') == 'start'
                        ):
                            for target_staff in target_staves:
                                if 0 <= target_staff < n_staves:
                                    all_repeat[target_staff][0].append(
                                        ['noNote', repeat_name, measNum]
                                    )

                # Extract clef indications for each staff.
                for attr in j:
                    if attr.tag == 'clef':
                        sign_elem = attr.find('sign')
                        line_elem = attr.find('line')

                        # Preserve the current requirement for sign and line.
                        if sign_elem is None or line_elem is None:
                            continue

                        sign = sign_elem.text
                        line = line_elem.text
                        clef_id = f"{sign}{line}"

                        # Include the clef's octave transposition, if present.
                        octave_change = attr.find('clef-octave-change')

                        if octave_change is not None and octave_change.text:
                            offset = int(octave_change.text)
                            clef_id += (
                                f"+{offset}" if offset > 0 else f"{offset}"
                            )

                        # Convert MusicXML staff numbering to zero-based indices.
                        clef_staff = int(attr.get('number', '1')) - 1

                        # Track clef changes independently for each staff.
                        if 0 <= clef_staff < n_staves:
                            current_clef[clef_staff] = clef_id
                            has_new_clef[clef_staff] = True

            # --- Handle forward elements for voice alignment ---

            # Represent temporal displacements associated with omitted rests
            # or voice alignment, preserving the existing implementation.
            if j.tag == 'forward':
                duration = float(j.find('duration').text) * divisions
                fw = False

                # Identify neighboring note elements to determine the voice.
                if idj < len(i) - 1:
                    if i[idj + 1].tag == 'note':
                        fw = True
                        voice_id = 1

                    if i[idj - 1].tag == 'note':
                        fw = True
                        voice_id = -1
                else:
                    if i[idj - 1].tag == 'note':
                        fw = True
                        voice_id = -1

                if fw:
                    hide = 'no'

                    # Determine the voice from the neighboring note.
                    voice_num = int(i[idj + voice_id].find('voice').text)

                    # Prefer the explicit MusicXML staff number.
                    staff_text = j.findtext('staff')

                    staff = (
                        int(staff_text) - 1
                        if staff_text
                        else (voice_num - 1) // 4
                    )

                    # Convert the voice number to a local index (0–3).
                    voice = (voice_num - 1) % 4

                    # Report staff indices outside the declared range.
                    if staff >= n_staves:
                        print(
                            f"ERROR: voice={voice_num}, staff={staff}, "
                            f"voice_local={voice}, n_staves={n_staves}, "
                            f"measure={measNum}"
                        )

                    # Preserve the existing anacrusis handling.
                    if voice == 0:
                        forward_anacruxis = True

                    if forward_anacruxis is False:
                        # Advance the event counter for the selected voice.
                        accum[staff][voice] += 1

                        # Register the hidden temporal event.
                        all_rhythm[staff][voice].append(
                            [str(accum[staff][voice]) + hide, duration, measNum]
                        )

                        all_pitch[staff][voice].append(
                            [str(accum[staff][voice]) + hide, duration, measNum]
                        )

                    hide = ''

                fw = False

            # --- Identify the staff and voice of each note ---

            if j.tag == 'note':
                # Retrieve the MusicXML voice number.
                voice_elem = j.find('voice')

                # Preserve the existing handling of notes without a voice.
                if voice_elem is None:
                    continue

                # Convert the voice number to an integer.
                try:
                    voice_num = int(voice_elem.text)
                except (ValueError, TypeError):
                    voice_num = 1

                # Prefer the explicit MusicXML staff assignment.
                staff_text = j.findtext('staff')

                staff = (
                    int(staff_text) - 1
                    if staff_text
                    else (voice_num - 1) // 4
                )

                # Convert the voice number to a local index (0–3).
                voice = (voice_num - 1) % 4

                # --- Retrieve note visibility ---

                # Preserve the MusicXML print-object attribute.
                # Use an empty string when the attribute is absent.
                hide = j.get('print-object', '')

                # b. Find notes that aren't part of a chord
                if (j.find('chord') is None):
                    # --- Identify the note and retrieve its coordinates ---

                    # Increment the event counter for the current staff and voice.
                    accum[staff][voice] += 1

                    # Construct the note identifier, preserving visibility data.
                    idx = str(accum[staff][voice]) + hide

                    # Retrieve the graphical coordinates from MusicXML.
                    x_text = j.get('default-x')
                    y_text = j.get('default-y')

                    # Convert coordinates to floats when available.
                    dx = float(x_text) if x_text is not None else 'noX'
                    dy = float(y_text) if y_text is not None else 'noY'

                    # --- Extract dotted-note information ---

                    # Count the dot elements associated with the note.
                    if j.find('dot') is not None:
                        dots = len(j.findall('dot'))

                        # Calculate the duration multiplier for dotted notes.
                        dot = (
                            (0.5 ** dots)
                            * ((1 / (0.5 ** dots)) - 1)
                        ) + 1

                        # Record the presence of a dotted note.
                        all_dot[staff][voice].append(
                            [idx, 1, measNum]
                        )

                    else:
                        # Preserve the original duration for undotted notes.
                        dot = 1

                        # Record the absence of dots.
                        all_dot[staff][voice].append(
                            [idx, 0, measNum]
                        )

                    # --- Extract tuplet time modifications ---

                    # Calculate the rhythmic scaling factor for tuplets.
                    if j.find('time-modification') is not None:
                        tupl = (
                            float(j.find('time-modification/normal-notes').text)
                            / float(j.find('time-modification/actual-notes').text)
                        )
                    else:
                        # Preserve the original duration when no tuplet is present.
                        tupl = 1

                    # --- Calculate rhythmic duration ---

                    # Retrieve the notated figure and MusicXML duration.
                    type_elem = j.find('type')
                    duration_elem = j.find('duration')

                    # Grace notes do not contribute to the measured duration.
                    if j.find('grace') is not None:
                        rhythmic_duration = 0.0

                    # Prefer the notated figure when its type is recognized.
                    elif type_elem is not None and type_elem.text in rhFig:
                        # Apply the existing dot and tuplet multipliers.
                        rhythmic_duration = (
                            rhFig[type_elem.text] * dot * tupl
                        )

                    # Fall back to MusicXML duration when type is unavailable.
                    elif duration_elem is not None:
                        # Duration already incorporates rhythmic modifications.
                        rhythmic_duration = (
                            float(duration_elem.text) * divs
                        )

                    # Assign zero duration when no supported data is available.
                    else:
                        rhythmic_duration = 0.0

                    # --- Record rhythmic events and graphical coordinates ---

                    # Retrieve the visibility attribute when explicitly present.
                    for k in j.items():
                        if k[0] == 'print-object':
                            hide = j.attrib['print-object']

                    # Store the note identifier, rhythmic duration, and measure.
                    all_rhythm[staff][voice].append(
                        [
                            str(accum[staff][voice]) + hide,
                            rhythmic_duration,
                            measNum
                        ]
                    )

                    # Store the note identifier and graphical coordinates.
                    all_xy[staff][voice].append(
                        [
                            str(accum[staff][voice]) + hide,
                            [dx, dy],
                            measNum
                        ]
                    )

                    # Accumulate measure durations using voice 1.
                    # This supports the analysis of measure-duration differences.
                    if j.find('voice').text == '1':
                        meas_index = idi

                        if 0 <= meas_index < len(durations):
                            durations[meas_index] += rhythmic_duration

                    # --- Identify and record musical rests ---

                    # Record whether the current event contains a rest.
                    if j.find('rest') is not None:
                        all_rest[staff][voice].append(
                            [idx, 1, measNum]
                        )
                    else:
                        all_rest[staff][voice].append(
                            [idx, 0, measNum]
                        )

                    # --- Extract ornaments and trill indications ---

                    # Initialize the ornament state for the current note.
                    current_ornament = 'none'

                    ornaments_elem = j.find('notations/ornaments')

                    if ornaments_elem is not None:
                        # Extract each ornament and its relevant attributes.
                        for orn in ornaments_elem:
                            orn_tag = orn.tag
                            orn_text = f": {orn.text}" if orn.text else ""

                            attrs = '_'.join(
                                f"{k}:{v}" for k, v in orn.items()
                                if k not in [
                                    'default-x',
                                    'default-y',
                                    'relative-x',
                                    'relative-y'
                                ]
                            )

                            current_ornament = (
                                orn_tag
                                + orn_text
                                + (('_' + attrs) if attrs else '')
                            )

                    else:
                        # Carry forward an active wavy-line indication.
                        if (
                            'wavy-line_start' in ornament
                            and 'wavy-line_stop' not in ornament
                        ):
                            current_ornament = ornament

                    # Reset the ornament when the previous state indicates a stop.
                    if 'wavy-line_stop' in ornament:
                        current_ornament = 'none'

                    # Record the ornament and update its state.
                    all_ornam[staff][voice].append(
                        [idx, current_ornament, measNum]
                    )

                    ornament = current_ornament

                    # --- Extract fermata indications ---

                    # Identify the fermata and retrieve its orientation.
                    if j.find('notations/fermata') is not None:
                        fermiType = j.find('notations/fermata').get(
                            'type', 'upright'
                        )

                        # Append the fermata text when available.
                        if j.find('notations/fermata').text is not None:
                            fermiType = (
                                fermiType + j.find('notations/fermata').text
                            )

                        # Record the fermata in the corresponding notation class.
                        all_fermata[staff][voice].append(
                            [idx, fermiType, measNum]
                        )

                    else:
                        # Record the absence of a fermata.
                        all_fermata[staff][voice].append(
                            [idx, 'none', measNum]
                        )

                    # --- Extract articulation markings ---

                    # Retrieve the articulation elements associated with the note.
                    articulations_elem = j.find('notations/articulations')

                    if articulations_elem is not None:
                        art_parts = []

                        # Collect each articulation name and its type attribute.
                        for a in articulations_elem:
                            part = a.tag

                            if a.get('type'):
                                part += a.get('type')

                            art_parts.append(part)

                        # Combine the articulation identifiers.
                        art_val = ''.join(art_parts)

                    else:
                        # Record the absence of articulation markings.
                        art_val = 'none'

                    # Store the articulation value in the notation class.
                    all_artic[staff][voice].append(
                        [idx, art_val, measNum]
                    )

                    # --- Extract and track slur indications ---

                    # Retrieve the slur indication for the current note.
                    slur_elem = j.find('notations/slur')
                    slur_val = '0'

                    if slur_elem is not None:
                        slur_type = slur_elem.get('type')

                        # Activate the slur for the current and following notes.
                        if slur_type == 'start':
                            in_slur[staff][voice] = '1'
                            slur_val = '1'

                        # Include the closing note, then deactivate the slur.
                        elif slur_type == 'stop':
                            slur_val = '1'
                            in_slur[staff][voice] = '0'

                        # Preserve the current state for other slur types.
                        else:
                            slur_val = in_slur[staff][voice]

                    else:
                        # Inherit the active slur state when no marker is present.
                        slur_val = in_slur[staff][voice]

                    # Store the slur value for the current musical event.
                    all_slur[staff][voice].append(
                        [idx, slur_val, measNum]
                    )

                    # --- Record dynamic wedge indications ---

                    # Store the active wedge type or its absence.
                    if wedgy:
                        all_wedge[staff][voice].append(
                            [idx, wedge, measNum]
                        )
                    else:
                        all_wedge[staff][voice].append(
                            [idx, '0', measNum]
                        )

                    # --- Record agogic and expressive indications ---

                    # Store the current agogic or expressive indication.
                    all_agogExpr[staff][voice].append(
                        [idx, ae, measNum]
                    )

                    # --- Record octave-shift indications ---

                    # Store the active octave shift or its absence.
                    if octavyLine:
                        all_octave[staff][voice].append(
                            [idx, octaveLine, measNum]
                        )
                    else:
                        all_octave[staff][voice].append(
                            [idx, '0', measNum]
                        )

                    # --- Record musical repetition signs ---

                    # Preserve the current repeat-box representation.
                    if in_repeat_box:
                        pending_repeat_sign = (
                            pending_repeat_sign
                            + 'repeatBox'
                            + repeat_box_id
                            + '_'
                        )

                    # Record repetition indications only in the first voice.
                    if voice == 0:
                        if len(pending_repeat_sign) == 0:
                            all_repeat[staff][voice].append(
                                [idx, 'none', measNum]
                            )
                        else:
                            all_repeat[staff][voice].append(
                                [idx, pending_repeat_sign, measNum]
                            )

                    # --- Record clef indications ---

                    # Record a newly declared clef for the current staff.
                    if has_new_clef[staff]:
                        all_clefs[staff][voice].append(
                            [idx, current_clef[staff], measNum]
                        )

                    else:
                        # Mark the continuation of the current clef.
                        all_clefs[staff][voice].append(
                            [idx, current_clef[staff] + 'T', measNum]
                        )

                # --- Record ties and dynamic indications ---

                # Process notes that are neither chord continuations nor rests.
                if j.find('chord') is None and j.find('rest') is None:

                    # Record the beginning of a tie.
                    if (
                        j.find('tie') is not None
                        and j.find('tie').attrib['type'] == 'start'
                    ):
                        all_tie[staff][voice].append(
                            [idx, 1, measNum]
                        )
                    else:
                        all_tie[staff][voice].append(
                            [idx, 0, measNum]
                        )

                    # Record explicit dynamics or their continuation.
                    if dynBool:
                        all_dynamic[staff][voice].append(
                            [idx, dyn, measNum]
                        )
                    else:
                        all_dynamic[staff][voice].append(
                            [idx, dyn + 'T', measNum]
                        )

                # --- Extract accidentals, pitches, and melodic intervals ---

                # Process pitched events, including chord notes.
                if j.find('rest') is None:

                    # Record the explicit accidental or its absence.
                    if j.find('accidental') is not None:
                        all_alter[staff][voice].append(
                            [idx, alter + j.find('accidental').text, measNum]
                        )
                    else:
                        all_alter[staff][voice].append(
                            [idx, alter + 'none', measNum]
                        )

                    # Calculate pitch from step, octave, and alteration.
                    step = PITCH_CLASS_MIDI[j.find('pitch/step').text]
                    octave = int(j.find('pitch/octave').text) * 12

                    if j.find('pitch/alter') is not None:
                        alterP = int(j.find('pitch/alter').text)
                    else:
                        alterP = 0

                    # Record the calculated pitch.
                    all_pitch[staff][voice].append(
                        [idx, step + octave + alterP, measNum]
                    )

                    # Calculate the interval relative to the previous pitch.
                    if prev_pitch[staff][voice] is not None:
                        interval = (
                            (step + octave + alterP)
                            - prev_pitch[staff][voice]
                        )
                    else:
                        interval = 'none'

                    # Record the melodic interval.
                    all_pInt[staff][voice].append(
                        [idx, interval, measNum]
                    )

                    # Update the previous pitch for this staff and voice.
                    prev_pitch[staff][voice] = step + octave + alterP

                # --- Reset temporary notation states ---

                # Clear event-specific alteration, dynamic, and expression states.
                alter = ''
                dynBool = False
                ae = 'none'

                # Reset visibility and pending repetition information.
                hide = ''
                pending_repeat_sign = ''

                # Clear the new-clef flag for the current staff.
                has_new_clef[staff] = False

    # --- Close unfinished ties and dynamic wedges ---

    # Handle potentially incomplete MusicXML notation at the end of the score.
    # Process each staff and voice independently.
    for staff_idx in range(n_staves):
        for voice_idx in range(4):

            # Add a closing marker when the final tie remains open.
            if all_tie[staff_idx][voice_idx]:
                last_tie = all_tie[staff_idx][voice_idx][-1]

                if last_tie[1] == 1:
                    all_tie[staff_idx][voice_idx].append(
                        [last_tie[0], 0, last_tie[2]]
                    )

            # Add a stop marker when the final wedge remains active.
            if all_wedge[staff_idx][voice_idx]:
                last_wedge = all_wedge[staff_idx][voice_idx][-1]

                if last_wedge[1] != '0':
                    all_wedge[staff_idx][voice_idx].append(
                        [last_wedge[0], 'stop', last_wedge[2]]
                    )

    # --- Organize rhythmic events by measure ---

    # Group rhythmic event indices by their actual measure numbers,
    # preserving the independent structure of each staff and voice.
    rhythm_sorted = []

    for staff_idx in range(n_staves):
        rhythm_sorted_per_stave = []

        for voice_idx in range(4):

            # Create a dictionary of event indices grouped by measure.
            by_measure = defaultdict(list)

            for item in all_rhythm[staff_idx][voice_idx]:
                by_measure[item[2]].append(item[0])

            # Store the measure-based organization for the current voice.
            rhythm_sorted_per_stave.append(by_measure)

        # Store the organized voices for the current staff.
        rhythm_sorted.append(rhythm_sorted_per_stave)

    # --- Extract and register measure barlines ---

    # Revisit each measure to identify its left and right barlines.
    for idi, i in enumerate(focus_part):
        measNum = int(meas_num_list[idi])
        forward_anacruxis = False

        # Initialize the representations of both measure boundaries.
        barlines = ['no', 'no']

        # Retrieve barline styles and repetition directions.
        for j in i.iter('barline'):

            # Process the left barline.
            if j.get('location') == 'left':

                if j.find('bar-style') is not None:
                    barlines[0] = j.find('bar-style').text

                if j.find('repeat') is not None:
                    barlines[0] = (
                        barlines[0] + j.find('repeat').get('direction')
                    )

            # Process the right barline.
            elif j.get('location') == 'right':

                if j.find('bar-style') is not None:
                    barlines[1] = j.find('bar-style').text

                if j.find('repeat') is not None:
                    barlines[1] = (
                        barlines[1] + j.find('repeat').get('direction')
                    )

        # Associate the barlines with the first and last rhythmic events.
        for staff_idx in range(n_staves):
            for voice_idx in range(4):

                # Retrieve the event indices for the current measure.
                measure_notes = rhythm_sorted[staff_idx][voice_idx].get(
                    measNum, []
                )

                # Skip voices without recorded events in this measure.
                if not measure_notes:
                    continue

                first_note = measure_notes[0]
                last_note = measure_notes[-1]

                # Register the left barline.
                all_barlines[staff_idx][voice_idx].append(
                    [first_note, barlines[0], measNum]
                )

                # Register the right barline.
                all_barlines[staff_idx][voice_idx].append(
                    [last_note, barlines[1], measNum]
                )

    # --- Add missing-measure rests to each voice ---

    # Process the rhythmic information of each staff independently.
    for i in range(len(all_rhythm)):

        # Collect the measure numbers already represented in each voice.
        existing_measures = [set() for _ in range(4)]

        for voice_idx in range(4):
            for item in all_rhythm[i][voice_idx]:
                existing_measures[voice_idx].add(item[2])

        # Identify measures without rhythmic events in each voice.
        missing_measures = [
            [m for m in meas_num_list if m not in existing_measures[voice_idx]]
            for voice_idx in range(4)
        ]

        # Insert a rest record for every missing measure.
        for voice_idx in range(4):
            for m in missing_measures[voice_idx]:
                m_idx = meas_num_list.index(m)

                all_rhythm[i][voice_idx].append(
                    ['add', durations[m_idx], m]
                )

            # Restore chronological ordering by measure number.
            all_rhythm[i][voice_idx].sort(
                key=lambda x: x[2]
            )

    # --- Calculate rhythmic intervals ---

    # Exclude events marked with 'no' or 'add' before computing
    # duration differences between consecutive rhythmic events.
    all_rInt = [
        [
            [
                [
                    filtered[i][0],
                    filtered[i - 1][1] - filtered[i][1],
                    filtered[i][2]
                ]
                for i in range(1, len(filtered))
            ]
            for filtered in [
                [
                    item
                    for item in sub
                    if 'no' not in item[0] and 'add' not in item[0]
                ]
                for sub in inner
            ]
        ]
        for inner in all_rhythm
    ]

    # --- Label notation classes ---

    # Prepend each notation class identifier to its corresponding data.
    # Preserve the original structure and ordering of all classes.

    # Rhythmic and pitch-related classes.
    all_rhythm = ['rhythmPond'] + [all_rhythm]
    all_pitch = ['pitchPond'] + [all_pitch]
    all_rInt = ['rhythmIntPond'] + [all_rInt]
    all_pInt = ['pitchIntPond'] + [all_pInt]

    # Accidentals, dynamics, and clefs.
    all_alter = ['accidentalPond'] + [all_alter]
    all_dynamic = ['dynamicPond'] + [all_dynamic]
    all_clefs = ['clefPond'] + [all_clefs]

    # Rests, augmentation dots, and ties.
    all_rest = ['restPond'] + [all_rest]
    all_dot = ['dotPond'] + [all_dot]
    all_tie = ['tiePond'] + [all_tie]

    # Slurs, wedges, and expressive indications.
    all_slur = ['slurPond'] + [all_slur]
    all_wedge = ['wedgePond'] + [all_wedge]
    all_agogExpr = ['agogExpressPond'] + [all_agogExpr]

    # Articulations, ornaments, and structural indications.
    all_artic = ['articPond'] + [all_artic]
    all_ornam = ['ornamentPond'] + [all_ornam]
    all_barlines = ['barlinePond'] + [all_barlines]
    all_repeat = ['repetitionPond'] + [all_repeat]
    all_octave = ['octavePond'] + [all_octave]
    all_fermata = ['fermataPond'] + [all_fermata]

    # --- Return organized notation data ---

    # Each notation class preserves its label and nested data structure.
    # The final two elements contain event coordinates and measure durations.
    # Preserve the order of all 21 returned elements.

    return (
        all_rhythm,
        all_pitch,
        all_rInt,
        all_pInt,
        all_alter,
        all_dynamic,
        all_clefs,
        all_rest,
        all_dot,
        all_tie,
        all_slur,
        all_wedge,
        all_agogExpr,
        all_artic,
        all_ornam,
        all_barlines,
        all_repeat,
        all_octave,
        all_fermata,
        all_xy,
        durations
    )