"""Sort the files in a folder into sub-folders by type."""

import os
import shutil

CATEGORIES = {
    "Images": {".jpg", ".jpeg", ".png", ".gif", ".bmp", ".svg", ".webp"},
    "Documents": {".pdf", ".doc", ".docx", ".txt", ".md", ".rtf", ".odt", ".ppt", ".pptx", ".xls", ".xlsx", ".csv"},
    "Code": {".py", ".js", ".ts", ".java", ".c", ".cpp", ".h", ".html", ".css", ".json", ".sh"},
    "Archives": {".zip", ".tar", ".gz", ".7z", ".rar"},
    "Audio": {".mp3", ".wav", ".flac"},
    "Video": {".mp4", ".mkv", ".mov", ".avi"},
}


def category_for(filename):
    extension = os.path.splitext(filename)[1].lower()

    for category, extensions in CATEGORIES.items():
        if extension in extensions:
            return category

    return "Other"


def unique_destination(path, taken):
    """Return path, or path with _1, _2 ... added to the name, so nothing is overwritten."""

    base, extension = os.path.splitext(path)
    candidate, counter = path, 1

    while os.path.exists(candidate) or candidate in taken:
        candidate = f"{base}_{counter}{extension}"
        counter += 1

    return candidate


def plan_organize(folder):
    """List the (source, destination) moves needed. Only files directly inside the folder are
    considered; hidden files and symbolic links are left alone."""

    moves, taken = [], set()

    for name in sorted(os.listdir(folder)):
        source = os.path.join(folder, name)

        if name.startswith(".") or os.path.islink(source) or not os.path.isfile(source):
            continue

        destination = unique_destination(os.path.join(folder, category_for(name), name), taken)
        taken.add(destination)
        moves.append((source, destination))

    return moves


def apply_moves(moves):
    for source, destination in moves:
        os.makedirs(os.path.dirname(destination), exist_ok=True)
        shutil.move(source, destination)
