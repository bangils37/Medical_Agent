# Streaming Buffer Logic

## Overview
Streaming HTML content to the UI can be tricky because partial chunks might split an HTML tag (e.g., `<p>` becoming `<p` and `>`), which breaks the browser's DOM rendering during the stream.

## Implementation Details
We implemented a tag-aware buffering mechanism in the `chat-stream` endpoint.

### Logic:
1. Initialize an empty `buffer`.
2. Iterate through each character of the response.
3. If the character is `<`, set `in_tag = True`.
4. If the character is `>`, set `in_tag = False`.
5. Only `yield` the accumulated buffer when `in_tag` is `False`.
6. This ensures that HTML tags are always delivered as a single atomic unit.

### Example:
- Text: `<b>Hello</b>`
- Without buffer: `<b>`, `Hel`, `lo<`, `/b>` (Breaks at `lo<`)
- With buffer: `<b>`, `H`, `e`, `l`, `l`, `o`, `</b>` (Safe)

## Fallback Mechanism
If the response contains complex Markdown elements like tables (`|`), the system bypasses HTML formatting and returns raw Markdown. The frontend is responsible for rendering these complex blocks.
