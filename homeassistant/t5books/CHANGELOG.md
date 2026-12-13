# Changelog

## 2.4.0

- PDFs with text in the library folder: listed with the title and author from the PDF,
  and reflowed like an EPUB (running headers and page numbers out, paragraphs, chapters
  at the bookmarks). Not for scans or two-column documents.

## 2.3.0

- A book in parts now comes with the whole book's contents (`toc` records), so a part
  on the reader knows where it lies in the book: reading position sync over MQTT
  (firmware 2.3.0) finds the same place on another reader.

## 2.2.1

- No change to the add-on (its version follows the firmware's).

## 2.1.1

- No change to the add-on (its version follows the firmware's).

## 2.1.0

- First version: the EPUB/TXT books in a folder (Calibre's OPF beside a book for its
  title, authors and date), typeset per profile by bookprep and downloaded by the
  reader over Wi-Fi (firmware 2.1.0: Menu, Book server). Books too big for the reader
  come in parts that fit. Newest books typeset ahead of time; a page for browsers.
