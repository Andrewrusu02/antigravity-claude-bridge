# UX and UI check

For a new or clearly changed screen, form or flow. Follow the project's own design system first.

## Copy into the review prompt

Copy the lines that match, under `ALSO CHECK`. All of them can be checked by reading the code.

- Loading, empty, error, success and no permission are all handled.
- An error says what went wrong and what to do next. What the user typed is kept.
- A second click cannot send twice. Deleting asks first or can be undone.
- Everything that can be clicked is a real button or link, and works with the keyboard.
- Each field has a real label, each image a suitable alt text, each icon button a name.
- Errors are linked to their field and announced. A dialog takes the focus and gives it back.
- Color is never the only signal. The focus outline is not removed without a replacement.
- Movement respects the reduced motion setting.
- Images have dimensions. Long lists are paged or loaded in parts.

## Check yourself on the real page

Antigravity reads code, so do not present its answer as a visual test. If you can open the page, check it. If you cannot, say so.

- At about 375 px and on a desktop, nothing overflows. The same with text at 200%.
- With the keyboard only, the order is logical and the focus is visible. Dark mode works, if there is one.
- Text contrast is at least 4.5:1 (3:1 for large text). Touch targets are at least 24 px, better 44.
- Long names, long translations and missing images do not break the layout, and it does not jump while loading.
- The main action is obvious, and buttons say what happens.
