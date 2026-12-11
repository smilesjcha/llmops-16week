// Render the course-authored Markdown links while leaving the rest of each cue as text.
function appendNoteText(paragraph, text) {
  const pattern = /\[([^\]\n]+)\]\((https:\/\/[^\s)]+)\)/g;
  let start = 0;
  for (const match of text.matchAll(pattern)) {
    paragraph.append(text.slice(start, match.index));
    const link = document.createElement('a');
    link.href = match[2];
    link.textContent = match[1];
    link.target = '_blank';
    link.rel = 'noopener noreferrer';
    paragraph.append(link);
    start = match.index + match[0].length;
  }
  paragraph.append(text.slice(start));
}
