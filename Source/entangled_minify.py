# Compresses the source code for 3e-entangled.moz, which is too big for the Mozaic source window.
# python3 entangled_minify_v2.py 3e-entangled.moz 3e-entangled.min.moz

#!/usr/bin/env python3

import argparse
import subprocess
import re
from pathlib import Path

GUARD_NAME = "SourceEndGuard"
MAX_ARRAY_LINE = 480
MAX_ARRAY_ITEMS = 64


def protect_braces_and_remove_comment(line):
    """
    Removes // comments outside {...}.
    Replaces {...} blocks temporarily with placeholders.
    Returns:
        code, protected_blocks
    """
    result = []
    protected = []

    i = 0
    while i < len(line):

        # Inline comment outside a protected {...} block
        if line.startswith("//", i):
            break

        # Protected text block
        if line[i] == "{":
            start = i
            depth = 1
            i += 1

            while i < len(line) and depth > 0:
                if line[i] == "{":
                    depth += 1
                elif line[i] == "}":
                    depth -= 1
                i += 1

            if depth != 0:
                raise ValueError(f"Unclosed protected text block:\n{line.rstrip()}")

            block = line[start:i]
            placeholder = f"@@__BRACE_{len(protected)}__@@"

            protected.append(block)
            result.append(placeholder)
            continue

        result.append(line[i])
        i += 1

    return "".join(result), protected


def restore_braces(line, protected):
    for i, block in enumerate(protected):
        placeholder = f"@@__BRACE_{i}__@@"
        line = line.replace(placeholder, block)

    return line


def minify_code_part(line):
    """
    Conservative Mozaic whitespace minification.

    Does NOT:
    - join statements
    - join lines
    - rename variables
    - understand arrays
    """

    # Leading/trailing whitespace
    line = line.strip()

    # Multiple spaces/tabs -> one space
    line = re.sub(r"[ \t]+", " ", line)

    # No spaces around punctuation
    # line = re.sub(r"\s*([,\(\)\[\]])\s*", r"\1", line)

    # No spaces around operators.
    # Long operators must come first.
    line = re.sub(r"\s*(<>|<=|>=|[=<>+\-*/%])\s*", r"\1", line)

    return line


def minify_line(line):
    code, protected = protect_braces_and_remove_comment(line)

    code = minify_code_part(code)

    if not code:
        return ""

    return restore_braces(code, protected)


def minify_source(source):
    output = ["//Preprocessed code, do not edit. Source code: https://github.com/c-sharp-11/mozaic-entangled"]

    for line_number, line in enumerate(source.splitlines(), start=1):
        try:
            line = minify_line(line)
        except ValueError as exc:
            raise ValueError(f"Error in source line {line_number}:\n{exc}") from exc

        # Remove empty lines
        if line:
            output.append(line)

    return "\n".join(output)


def append_end_guard(source):
    guard_header = f"@{GUARD_NAME}"

    if re.search(rf"(?m)^\s*{re.escape(guard_header)}\s*$", source):
        return source, False

    guard = f"\n@{GUARD_NAME}\n" f"Log {{3E Entangled}}\n" f"@End\n"

    return source.rstrip() + guard, True


def byte_size(text):
    return len(text.encode("utf-8"))


def main():
    parser = argparse.ArgumentParser(
        description="Conservative Mozaic source-code minifier"
    )

    parser.add_argument("input", type=Path, help="Readable Mozaic source file")

    parser.add_argument("output", type=Path, help="Minified Mozaic source file")

    parser.add_argument(
        "--no-guard", action="store_true", help="Do not append @SourceEndGuard"
    )

    parser.add_argument("--clipboard", action="store_true", help="Copy output to macOS clipboard")
    args = parser.parse_args()

    source = args.input.read_text(encoding="utf-8")

    minified = minify_source(source)
    minified = compact_velo_patterns(minified)
    minified = compact_chord_tones(minified)
    minified = compact_scales(minified)
    minified = compact_fills(minified)
    minified = compact_forms(minified)
    # minified = compact_seed_pool(minified)  # minified seedPool causes crash
    minified = compact_rhythms(minified)

    guard_added = False
    if not args.no_guard:
        minified, guard_added = append_end_guard(minified)

    # Final newline
    minified = minified.rstrip() + "\n"

    args.output.write_text(minified, encoding="utf-8")

    source_bytes = byte_size(source)
    output_bytes = byte_size(minified)

    source_lines = len(source.splitlines())
    output_lines = len(minified.splitlines())

    reduction = (
        100.0 * (source_bytes - output_bytes) / source_bytes if source_bytes else 0.0
    )

    print(f"Source:    {source_bytes:8d} bytes / {source_lines:5d} lines")
    print(f"Minified:  {output_bytes:8d} bytes / {output_lines:5d} lines")
    print(f"Reduction: {reduction:7.2f} %")

    if guard_added:
        print(f"End guard: @{GUARD_NAME} appended")
    elif not args.no_guard:
        print(f"End guard: @{GUARD_NAME} already present")

    if args.clipboard:
        try:
            subprocess.run(["pbcopy"], input=args.output.read_bytes(), check=True)
        except (OSError, subprocess.CalledProcessError) as exc:
            parser.exit(1, f"Output saved, but clipboard copy failed: {exc}\n")
        print("Minified source copied to clipboard.")


def compact_velo_patterns(source):
    name = "VELO_PATTERNS"
    size = 16

    pattern = re.compile(rf"^{name}\[(\d+)\]=\[([^\]]*)\]$")

    lines = source.splitlines()
    result = []
    definitions = []

    # Collect and validate definitions.
    for line in lines:
        match = pattern.match(line)

        if not match:
            continue

        index = int(match.group(1))
        items = [item.strip() for item in match.group(2).split(",")]

        expected_index = len(definitions) * size

        if index != expected_index:
            raise ValueError(f"{name}: expected index {expected_index}, found {index}")

        if len(items) != size:
            raise ValueError(
                f"{name}[{index}]: expected {size} values, found {len(items)}"
            )

        definitions.append((index, items))

    if not definitions:
        return source

    # Build compacted definitions, keeping each generated line
    # within MAX_ARRAY_LINE and splitting only at compartment boundaries.
    compacted = []
    group_index = None
    group_values = []

    for index, items in definitions:

        if group_index is None:
            group_index = index
            group_values = list(items)
            continue

        candidate_values = group_values + items
        candidate = f"{name}[{group_index}]=[" + ",".join(candidate_values) + "]"

        if (
            len(candidate_values) <= MAX_ARRAY_ITEMS
            and len(candidate) <= MAX_ARRAY_LINE
        ):
            group_values = candidate_values
        else:
            compacted.append(f"{name}[{group_index}]=[" + ",".join(group_values) + "]")
            group_index = index
            group_values = list(items)

    # Last group.
    compacted.append(f"{name}[{group_index}]=[" + ",".join(group_values) + "]")

    # Replace original definitions at the position of the first one.
    inserted = False

    for line in lines:
        if pattern.match(line):
            if not inserted:
                result.extend(compacted)
                inserted = True
            continue

        result.append(line)

    longest = max(len(line) for line in compacted)

    print(
        f"{name}: {len(definitions)} -> {len(compacted)} lines, "
        f"longest {longest} chars"
    )

    return "\n".join(result)


def compact_chord_tones(source):
    name = "CHORD_TONES"
    size = 3

    pattern = re.compile(rf"^{name}\[(\d+)\]=\[([^\]]*)\]$")

    lines = source.splitlines()
    result = []
    definitions = []

    # Collect and validate definitions.
    for line in lines:
        match = pattern.match(line)

        if not match:
            continue

        index = int(match.group(1))
        items = [item.strip() for item in match.group(2).split(",")]

        expected_index = len(definitions) * size

        if index != expected_index:
            raise ValueError(f"{name}: expected index {expected_index}, found {index}")

        if len(items) != size:
            raise ValueError(
                f"{name}[{index}]: expected {size} values, found {len(items)}"
            )

        definitions.append((index, items))

    if not definitions:
        return source

    # Build compacted definitions, keeping each generated line
    # within MAX_ARRAY_LINE and splitting only at compartment boundaries.
    compacted = []
    group_index = None
    group_values = []

    for index, items in definitions:

        if group_index is None:
            group_index = index
            group_values = list(items)
            continue

        candidate_values = group_values + items
        candidate = f"{name}[{group_index}]=[" + ",".join(candidate_values) + "]"

        if (
            len(candidate_values) <= MAX_ARRAY_ITEMS
            and len(candidate) <= MAX_ARRAY_LINE
        ):
            group_values = candidate_values
        else:
            compacted.append(f"{name}[{group_index}]=[" + ",".join(group_values) + "]")
            group_index = index
            group_values = list(items)

    # Last group.
    compacted.append(f"{name}[{group_index}]=[" + ",".join(group_values) + "]")

    # Replace original definitions at the position of the first one.
    inserted = False

    for line in lines:
        if pattern.match(line):
            if not inserted:
                result.extend(compacted)
                inserted = True
            continue

        result.append(line)

    longest = max(len(line) for line in compacted)

    print(
        f"{name}: {len(definitions)} -> {len(compacted)} lines, "
        f"longest {longest} chars"
    )

    return "\n".join(result)


def compact_scales(source):
    name = "SCALES"
    size = 12

    pattern = re.compile(rf"^{name}\[(\d+)\*(\d+)\]=\[([^\]]*)\]$")

    lines = source.splitlines()
    result = []
    definitions = []

    # Collect and validate definitions.
    for line in lines:
        match = pattern.match(line)

        if not match:
            continue

        factor = int(match.group(1))
        value = int(match.group(2))
        index = factor * value
        items = [item.strip() for item in match.group(3).split(",")]

        expected_index = len(definitions) * size

        if index != expected_index:
            raise ValueError(f"{name}: expected index {expected_index}, found {index}")

        if len(items) != size:
            raise ValueError(
                f"{name}[{index}]: expected {size} values, found {len(items)}"
            )

        definitions.append((index, items))

    if not definitions:
        return source

    # Build compacted definitions, splitting only at
    # 12-element compartment boundaries.
    compacted = []
    group_index = None
    group_values = []

    for index, items in definitions:

        if group_index is None:
            group_index = index
            group_values = list(items)
            continue

        candidate_values = group_values + items
        candidate = f"{name}[{group_index}]=[" + ",".join(candidate_values) + "]"

        if (
            len(candidate_values) <= MAX_ARRAY_ITEMS
            and len(candidate) <= MAX_ARRAY_LINE
        ):
            group_values = candidate_values
        else:
            compacted.append(f"{name}[{group_index}]=[" + ",".join(group_values) + "]")
            group_index = index
            group_values = list(items)

    compacted.append(f"{name}[{group_index}]=[" + ",".join(group_values) + "]")

    # Replace definitions at position of first original definition.
    inserted = False

    for line in lines:
        if pattern.match(line):
            if not inserted:
                result.extend(compacted)
                inserted = True
            continue

        result.append(line)

    longest = max(len(line) for line in compacted)

    print(
        f"{name}: {len(definitions)} -> {len(compacted)} lines, "
        f"longest {longest} chars"
    )

    return "\n".join(result)


def compact_fills(source):
    name = "FILLS"
    size = 16

    pattern = re.compile(rf"^{name}\[(\d+)\*(\w+)\]=\[([^\]]*)\]$")

    lines = source.splitlines()
    result = []
    definitions = []

    # Collect and validate definitions.
    for line in lines:
        match = pattern.match(line)

        if not match:
            continue

        factor = int(match.group(1))
        index = factor * size
        items = [item.strip() for item in match.group(3).split(",")]

        expected_index = (len(definitions) + 1) * size

        if index != expected_index:
            raise ValueError(f"{name}: expected index {expected_index}, found {index}")

        if len(items) > size:
            raise ValueError(
                f"{name}[{index}]: maximum {size} values, found {len(items)}"
            )

        if len(items) < 1:
            raise ValueError(f"{name}[{index}]: empty definition")

        # Validate number of rhythm pairs.
        length = int(items[0])

        if length > 7:
            raise ValueError(f"{name}[{index}]: maximum 7 rhythm pairs, found {length}")

        # Pad to compartment size.
        items += ["0"] * (size - len(items))

        definitions.append((index, items))

    if not definitions:
        return source

    # Build compacted definitions.
    compacted = []
    group_index = None
    group_values = []

    for index, items in definitions:

        if group_index is None:
            group_index = index
            group_values = list(items)
            continue

        candidate_values = group_values + items
        candidate = f"{name}[{group_index}]=[" + ",".join(candidate_values) + "]"

        if (
            len(candidate_values) <= MAX_ARRAY_ITEMS
            and len(candidate) <= MAX_ARRAY_LINE
        ):
            group_values = candidate_values
        else:
            compacted.append(f"{name}[{group_index}]=[" + ",".join(group_values) + "]")
            group_index = index
            group_values = list(items)

    compacted.append(f"{name}[{group_index}]=[" + ",".join(group_values) + "]")

    # Replace original definitions.
    inserted = False

    for line in lines:
        if pattern.match(line):
            if not inserted:
                result.extend(compacted)
                inserted = True
            continue

        result.append(line)

    longest = max(len(line) for line in compacted)

    print(
        f"{name}: {len(definitions)} -> {len(compacted)} lines, "
        f"longest {longest} chars"
    )

    return "\n".join(result)


def compact_forms(source):
    names = [
        "FORM_SECTIONS",
        "FORM_PITCH",
        "FORM_VELO",
        "FORM_GATE",
        "FORM_MOTION",
        "FORM_FILL",
    ]

    size = 16

    index_pattern = re.compile(r"^i=(\d+)\*FORM_ITEM_LENGTH$")
    array_patterns = {
        name: re.compile(rf"^{name}\[i\]=\[([^\]]*)\]$") for name in names
    }

    lines = source.splitlines()
    blocks = []
    consumed = set()

    pos = 0

    # Parse complete 8-line form blocks.
    while pos < len(lines):
        match = index_pattern.match(lines[pos])

        if not match:
            pos += 1
            continue

        form = int(match.group(1))

        if form != len(blocks) + 1:
            raise ValueError(f"Forms: expected form {len(blocks) + 1}, found {form}")

        if pos + 6 >= len(lines):
            raise ValueError(f"Form {form}: incomplete block")

        block = {}

        for offset, name in enumerate(names, start=1):
            line = lines[pos + offset]
            match_array = array_patterns[name].match(line)

            if not match_array:
                raise ValueError(
                    f"Form {form}: expected {name} " f"at block line {offset + 1}"
                )

            items = [item.strip() for item in match_array.group(1).split(",")]

            if len(items) != size:
                raise ValueError(
                    f"Form {form}, {name}: "
                    f"expected {size} values, found {len(items)}"
                )

            block[name] = items

        blocks.append((form, block))

        for n in range(pos, pos + 7):
            consumed.add(n)

        pos += 7

    if not blocks:
        return source

    # Pack each array independently.
    compacted = []

    for name in names:
        group_index = None
        group_values = []

        for form, block in blocks:
            index = form * size
            items = block[name]

            if group_index is None:
                group_index = index
                group_values = list(items)
                continue

            candidate_values = group_values + items
            candidate = f"{name}[{group_index}]=[" + ",".join(candidate_values) + "]"

            if (
                len(candidate_values) <= MAX_ARRAY_ITEMS
                and len(candidate) <= MAX_ARRAY_LINE
            ):
                group_values = candidate_values
            else:
                compacted.append(
                    f"{name}[{group_index}]=[" + ",".join(group_values) + "]"
                )

                group_index = index
                group_values = list(items)

        compacted.append(f"{name}[{group_index}]=[" + ",".join(group_values) + "]")

    # Replace original blocks at the first block position.
    first = min(consumed)
    result = []

    for pos, line in enumerate(lines):
        if pos == first:
            result.extend(compacted)

        if pos not in consumed:
            result.append(line)

    longest = max(len(line) for line in compacted)
    max_items = max(line.count(",") + 1 for line in compacted)

    print(
        f"FORMS: {len(blocks) * 8} -> {len(compacted)} lines, "
        f"{len(blocks)} forms, "
        f"longest {longest} chars, "
        f"max {max_items} items"
    )

    return "\n".join(result)


def compact_seed_pool(source):
    name = "seedPool"
    size = 16
    first_compartment = 1

    pattern = re.compile(rf"^{name}\[(\d+)\*(\d+)\]=\[([^\]]*)\]$")

    lines = source.splitlines()
    result = []
    definitions = []

    # Collect and validate definitions.
    for line in lines:
        match = pattern.match(line)

        if not match:
            continue

        factor = int(match.group(1))
        value = int(match.group(2))
        index = factor * value
        items = [item.strip() for item in match.group(3).split(",")]
        # items = [item.strip() for item in match.group(2).split(",")]

        expected_index = (first_compartment + len(definitions)) * size

        if index != expected_index:
            raise ValueError(f"{name}: expected index {expected_index}, found {index}")

        if len(items) != size:
            raise ValueError(
                f"{name}[{index}]: expected {size} values, found {len(items)}"
            )

        definitions.append((index, items))

    if not definitions:
        return source

    # Build compacted definitions, splitting only at
    # 16-element compartment boundaries.
    compacted = []
    group_index = None
    group_values = []

    for index, items in definitions:

        if group_index is None:
            group_index = index
            group_values = list(items)
            continue

        candidate_values = group_values + items
        candidate = f"{name}[{group_index}]=[" + ",".join(candidate_values) + "]"

        if (
            len(candidate_values) <= MAX_ARRAY_ITEMS
            and len(candidate) <= MAX_ARRAY_LINE
        ):
            group_values = candidate_values
        else:
            compacted.append(f"{name}[{group_index}]=[" + ",".join(group_values) + "]")
            group_index = index
            group_values = list(items)

    compacted.append(f"{name}[{group_index}]=[" + ",".join(group_values) + "]")

    # Replace definitions at position of first original definition.
    inserted = False

    for line in lines:
        if pattern.match(line):
            if not inserted:
                result.extend(compacted)
                inserted = True
            continue

        result.append(line)

    longest = max(len(line) for line in compacted)

    print(
        f"{name}: {len(definitions)} -> {len(compacted)} lines, "
        f"longest {longest} chars"
    )

    return "\n".join(result)


def compact_rhythms(source):
    names = [
        "RHYTHM_BEAT",
        "RHYTHM_SUB",
        "RHYTHM_ADVANCE",
        "RHYTHM_RESET",
        "RHYTHM_VELO",
        "RHYTHM_GATE",
    ]

    size = 16

    index_pattern = re.compile(r"^i=(\d+)\*16$")
    array_patterns = {
        name: re.compile(rf"^{name}\[i\]=\[([^\]]*)\]$") for name in names
    }

    lines = source.splitlines()
    blocks = []
    consumed = set()

    pos = 0

    # Parse complete 7-line rhythm blocks.
    while pos < len(lines):
        match = index_pattern.match(lines[pos])

        if not match:
            pos += 1
            continue

        rhythm = int(match.group(1))

        if rhythm != len(blocks) + 1:
            raise ValueError(
                f"Rhythms: expected rhythm {len(blocks) + 1}, " f"found {rhythm}"
            )

        if pos + 6 >= len(lines):
            raise ValueError(f"Rhythm {rhythm}: incomplete block")

        block = {}

        for offset, name in enumerate(names, start=1):
            line = lines[pos + offset]
            match_array = array_patterns[name].match(line)

            if not match_array:
                raise ValueError(
                    f"Rhythm {rhythm}: expected {name} " f"at block line {offset + 1}"
                )

            items = [item.strip() for item in match_array.group(1).split(",")]

            if len(items) != size:
                raise ValueError(
                    f"Rhythm {rhythm}, {name}: "
                    f"expected {size} values, found {len(items)}"
                )

            block[name] = items

        blocks.append((rhythm, block))

        for n in range(pos, pos + 7):
            consumed.add(n)

        pos += 7

    if not blocks:
        return source

    # Pack each of the six arrays independently.
    # compacted = []

    # for name in names:
    #     group_index = None
    #     group_values = []

    #     for rhythm, block in blocks:
    #         index = rhythm * size
    #         items = block[name]

    #         if group_index is None:
    #             group_index = index
    #             group_values = list(items)
    #             continue

    #         candidate_values = group_values + items
    #         candidate = f"{name}[{group_index}]=[" + ",".join(candidate_values) + "]"

    #         if len(candidate) <= MAX_ARRAY_LINE:
    #             group_values = candidate_values
    #         else:
    #             compacted.append(
    #                 f"{name}[{group_index}]=[" + ",".join(group_values) + "]"
    #             )

    #             group_index = index
    #             group_values = list(items)

    #     compacted.append(f"{name}[{group_index}]=[" + ",".join(group_values) + "]")

    # Pack each of the six arrays independently.
    compacted = []

    for name in names:
        group_index = None
        group_values = []

        for rhythm, block in blocks:
            index = rhythm * size
            items = block[name]

            if group_index is None:
                group_index = index
                group_values = list(items)
                continue

            candidate_values = group_values + items
            candidate = f"{name}[{group_index}]=[" + ",".join(candidate_values) + "]"

            if (
                len(candidate_values) <= MAX_ARRAY_ITEMS
                and len(candidate) <= MAX_ARRAY_LINE
            ):
                group_values = candidate_values

            else:
                compacted.append(
                    f"{name}[{group_index}]=[" + ",".join(group_values) + "]"
                )

                group_index = index
                group_values = list(items)

        compacted.append(f"{name}[{group_index}]=[" + ",".join(group_values) + "]")

    # Replace all original rhythm blocks at the position
    # where the first block occurred.
    first = min(consumed)
    result = []

    for pos, line in enumerate(lines):
        if pos == first:
            result.extend(compacted)

        if pos not in consumed:
            result.append(line)

    longest = max(len(line) for line in compacted)

    max_items = max(line.count(",") + 1 for line in compacted)

    print(
        f"RHYTHMS: {len(blocks) * 7} -> {len(compacted)} lines, "
        f"{len(blocks)} rhythms, "
        f"longest {longest} chars, "
        f"max {max_items} items"
    )

    return "\n".join(result)


if __name__ == "__main__":
    main()
