"""Read-only reader for L.A. Noire's WAD\x01 container.

Layout corroborated against the community out-wad-unpack.1sc reader and the
verified 243,551,115-byte L.A. Noire out.wad.nx fixture:
  header: magic[4], u32 member_count
  records: u32 member_id, u32 data_offset, u32 data_size (12 bytes each)
  names: u16 byte_length, UTF-8 path bytes, repeated member_count times
The name table starts at the end of the last record's data range, matching the
reference reader. This module never writes or extracts files to disk.
"""
from pathlib import PurePosixPath
import struct


class WADFormatError(ValueError):
    """A malformed or unsupported WAD container."""


def _read_exact(stream, size, label):
    if size < 0:
        raise WADFormatError(f"{label}: negative read size")
    data = stream.read(size)
    if len(data) != size:
        raise WADFormatError(
            f"{label}: truncated read ({len(data)} of {size} bytes)"
        )
    return data


def wad_members(stream, label="WAD", on_member=None):
    """Yield (member_path, member_bytes), validating metadata first.

    Optional on_member(index, entry_id, offset, size, name, data) is a
    read-only diagnostic hook; it does not change the yielded API.
    """
    file_size = stream.seek(0, 2)
    stream.seek(0)
    if file_size < 8:
        raise WADFormatError(f"{label}: shorter than the 8-byte header")
    header = _read_exact(stream, 8, f"{label} header")
    if header[:4] != b"WAD\x01":
        raise WADFormatError(f"{label}: unsupported WAD magic {header[:4]!r}")
    count = struct.unpack_from("<I", header, 4)[0]
    table_start = 8
    table_bytes = count * 12
    table_end = table_start + table_bytes
    if count == 0 or table_end > file_size:
        raise WADFormatError(
            f"{label}: member count {count} puts the table outside {file_size:#x} bytes"
        )

    records = []
    for index in range(count):
        stream.seek(table_start + index * 12)
        entry_id, offset, size = struct.unpack(
            "<III", _read_exact(stream, 12, f"{label} record {index}")
        )
        if offset < table_end or offset > file_size or size > file_size - offset:
            raise WADFormatError(
                f"{label}: record {index} id={entry_id:#x} range "
                f"{offset:#x}+{size:#x} is outside the data area"
            )
        records.append((entry_id, offset, size))

    # The reference WAD reader locates the sequential name table from the end
    # of the final record. Validate that this is also the end of the data area.
    names_at = records[-1][1] + records[-1][2]
    if names_at < table_end or names_at > file_size:
        raise WADFormatError(
            f"{label}: name table offset {names_at:#x} is outside the file"
        )
    ranges = sorted((off, off + size, i) for i, (_, off, size) in enumerate(records))
    previous_end = table_end
    for start, end, index in ranges:
        if start < previous_end:
            raise WADFormatError(
                f"{label}: record {index} overlaps the table or prior member"
            )
        if end > names_at:
            raise WADFormatError(
                f"{label}: record {index} extends into the name table"
            )
        previous_end = end
    if max(end for _, end, _ in ranges) != names_at:
        raise WADFormatError(
            f"{label}: final record does not terminate the data area"
        )

    names = []
    stream.seek(names_at)
    for index in range(count):
        raw_len = _read_exact(stream, 2, f"{label} name {index} length")
        name_len = struct.unpack("<H", raw_len)[0]
        if name_len == 0:
            raise WADFormatError(f"{label}: empty member name at index {index}")
        raw_name = _read_exact(stream, name_len, f"{label} name {index}")
        try:
            name = raw_name.decode("utf-8")
        except UnicodeDecodeError as exc:
            raise WADFormatError(
                f"{label}: member name {index} is not UTF-8"
            ) from exc
        path = PurePosixPath(name)
        if path.is_absolute() or not name or "\x00" in name or ".." in path.parts:
            raise WADFormatError(
                f"{label}: unsafe or invalid member path at index {index}: {name!r}"
            )
        names.append(name)
    if len(set(names)) != len(names):
        raise WADFormatError(f"{label}: duplicate member paths")

    for index, (name, (entry_id, offset, size)) in enumerate(zip(names, records)):
        stream.seek(offset)
        data = _read_exact(stream, size, f"{label} member {name!r}")
        if on_member is not None:
            on_member(index, entry_id, offset, size, name, data)
        yield name, data
