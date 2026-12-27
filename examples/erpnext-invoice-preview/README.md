# Synthetic invoice preview

This original demonstration contains a minimal Frappe application and isolated
JavaScript regression tests. It previews an existing Sales Invoice through a
GET endpoint after checking the current user's document and field permissions.
The application does not create, submit or update invoices.

Run the UI logic tests without a Frappe installation:

```text
node --test tests/ui_regression.cjs
```

The nine tests exercise safe rendering, validation, pending/error states,
rejected requests and stale-response handling using synthetic input.

The optional app lives in `app/engineering_team_demo`. Installing it requires
a compatible Frappe/ERPNext development site and explicit authorization. Review
the app and your site's version/permissions before installing it through your
normal Bench workflow. No automatic server setup, seed data, service changes or
account configuration is included. This repository's test commands do not
install the application or connect to a real site.

The previous machine-specific lab/provisioning/browser tools are excluded.
The current publication verified the UI logic and static app boundaries;
HTTP/document-permission behavior on a live site requires a separate test run.
