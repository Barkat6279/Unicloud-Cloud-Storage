# Visual and accessibility review

Reviewed customer and administrator routes, customer Settings sections, login and recovery, public/protected/invalid links, empty search results, customer file dialogs and administrator account management. The review command captures 117 states at desktop, tablet and phone widths; screenshots and contact sheets are in [visual-review](visual-review/report.json).

## Fixed

- Phone notification button hidden by an older CSS rule.
- Phone file actions requiring horizontal table scrolling; actions now remain visible and File details provides metadata.
- Narrow tablet Settings content; section navigation now sits above the content.
- Low-contrast muted text and primary button text, small touch controls, long names in rows and upload queues.
- Missing skip link, heading focus, keyboard menu navigation, overlay focus containment and background scroll locking.
- Generic network failures, initial-load failures without retry, form errors cleared by polling, lost partial bulk-operation failures and broken preview states.
- Invalid JSON and incorrectly typed request fields producing inappropriate server errors.

## Evidence and limits

The automated review checks page width, visible control names and JavaScript errors. It also checks two-line truncation for long activity/notification text, administrator table fit at narrow widths, and the folder-size em dash. Fixtures use readable sample filenames and a visible multi-pixel PNG. Keyboard and failure scenarios run against a real local HTTP server. Visual inspection uses the screenshots and contact sheets, including long filenames, phone dialogs and account forms. This does not establish WCAG certification, screen-reader compatibility across platforms or all-browser coverage.
