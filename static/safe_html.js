// Text typed by people or written by the AI must never run as code in someone's browser (XSS).

// Shows any text exactly as typed: <b> stays visible as "<b>".
function escapeHtml(value) {
    return String(value ?? '').replace(/[&<>"'`]/g, c => `&#${c.charCodeAt(0)};`);
}

// Formats AI answers (bold, lists, links) and removes anything that could run as code.
function renderMarkdown(text) {
    if (window.marked && window.DOMPurify) {
        return DOMPurify.sanitize(marked.parse(String(text ?? '')));
    }
    return escapeHtml(text).replace(/\n/g, '<br>');   // library did not load: plain text is still safe
}
