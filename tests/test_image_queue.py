from core.image_queue import ImageQueue


def test_image_queue_deduplicates_paths_and_removal_never_deletes_sources(tmp_path):
    source = tmp_path / "source.jpg"
    source.write_bytes(b"not modified")
    other = tmp_path / "other.jpg"
    other.write_bytes(b"also not modified")
    queue = ImageQueue()

    added = queue.add([source, source.parent / "." / source.name, other])
    assert len(added) == 2
    assert len(queue.paths()) == 2
    removed = queue.remove([source])
    assert len(removed) == 1
    assert source.read_bytes() == b"not modified"
    assert other in queue.paths()

    queue.clear()
    assert not queue.paths()
    assert other.read_bytes() == b"also not modified"
