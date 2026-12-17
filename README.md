### Whatsappchatbot

Whatsappchatbot

### AI file scanning API

The app exposes the following authenticated endpoint for scanning images and files
uploaded by a WhatsApp Flow:

```text
POST /api/method/whatsappchatbot.whatsappchatbot.api.ai_scan.scan_uploaded_file
```

Check that the route and provider configuration are available without uploading a
file:

```text
GET /api/method/whatsappchatbot.whatsappchatbot.api.ai_scan.get_ai_scan_status
```

Send a multipart request with a `file` field. Optional fields are `prompt` and
`provider_name`; otherwise the enabled default provider is used.

```bash
curl -X POST 'https://drheal.quantumberg.com/api/method/whatsappchatbot.api.ai_scan.scan_uploaded_file' \
  -H 'Authorization: token API_KEY:API_SECRET' \
  -F 'file=@customer-document.jpg' \
  -F 'prompt=Extract the customer name, document number, date, diagnosis, and amount as JSON.' \
  -F 'save_prescription=1'
```

The response contains `details` with the parsed JSON, `raw_text` with the original
AI response, and `prescription_name` when `save_prescription=1` creates a
Prescription record. Configure an enabled model in the **AI Model Provider**
DocType before calling the endpoint.

### Installation

You can install this app using the [bench](https://github.com/frappe/bench) CLI:

```bash
cd $PATH_TO_YOUR_BENCH
bench get-app $URL_OF_THIS_REPO --branch version-16
bench install-app whatsappchatbot
```

### Contributing

This app uses `pre-commit` for code formatting and linting. Please [install pre-commit](https://pre-commit.com/#installation) and enable it for this repository:

```bash
cd apps/whatsappchatbot
pre-commit install
```

Pre-commit is configured to use the following tools for checking and formatting your code:

- ruff
- eslint
- prettier
- pyupgrade
### CI

This app can use GitHub Actions for CI. The following workflows are configured:

- CI: Installs this app and runs unit tests on every push to `develop` branch.
- Linters: Runs [Frappe Semgrep Rules](https://github.com/frappe/semgrep-rules) and [pip-audit](https://pypi.org/project/pip-audit/) on every pull request.


### License

mit
