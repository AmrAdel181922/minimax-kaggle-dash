# Project rules for Claude

## Reading links (standing rule)
If a link cannot be read with the normal fetch/WebFetch tool (empty or title-only result, JavaScript-rendered page, "could not read"), do NOT guess and do NOT stop at "I couldn't open it". Open it directly in the pre-installed headless Chromium and read the rendered text, immediately:

    node tools/read_page.js "<url>" [screenshot.png]     # needs `require('playwright')` (pre-installed in cloud sessions)

(script: tools/read_page.js in this repo; it waits for network idle + 4 s and prints `document.body.innerText`). Then answer from what the page actually says. Login walls / blocked hosts: report that plainly instead. Never send private data (names, tokens, topics) in URLs.
