# Copyright (c) 2026, pooja and contributors
# For license information, please see license.txt

import json
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

import frappe
from frappe.model.document import Document


class AIModelProvider(Document):
	pass


@frappe.whitelist()
def get_provider_models(name):
	"""Return generation models available from a saved provider configuration."""
	provider = frappe.get_doc("AI Model Provider", name)
	if not provider.api_key:
		frappe.throw("API Key is required before fetching models.")

	url, headers = _models_request(provider)
	response = _request_json(url, headers)
	models = _extract_model_names(provider.provider_name, response)

	return {"models": models}


@frappe.whitelist()
def test_provider(name):
	"""Test a saved provider configuration by requesting its model list."""
	try:
		result = get_provider_models(name)
	except Exception as exc:
		frappe.log_error(frappe.get_traceback(), "AI provider connection test failed")
		return {"success": False, "message": str(exc)}

	return {
		"success": True,
		"message": frappe._("Connection successful. Found {0} models.").format(len(result["models"])),
	}


def _models_request(provider):
	provider_name = provider.provider_name
	base_url = (provider.api_base_url or "").strip().rstrip("/")

	if provider_name == "Google AI Studio":
		url = base_url or "https://generativelanguage.googleapis.com/v1beta/models"
		separator = "&" if "?" in url else "?"
		return f"{url}{separator}{urlencode({'key': provider.api_key})}", {}

	if provider_name in {"OpenAI", "OpenRouter", "Groq", "OpenCode Agent"}:
		defaults = {
			"OpenAI": "https://api.openai.com/v1",
			"OpenRouter": "https://openrouter.ai/api/v1",
			"Groq": "https://api.groq.com/openai/v1",
			"OpenCode Agent": "http://localhost:4096/v1",
		}
		url = base_url or defaults[provider_name]
		if not url.endswith("/models"):
			url += "/models"
		return url, {"Authorization": f"Bearer {provider.api_key}"}

	frappe.throw(
		frappe._("Model discovery is not supported for provider {0}.").format(provider_name or "(empty)")
	)


def _request_json(url, headers):
	request = Request(url, headers={"Accept": "application/json", **headers}, method="GET")
	try:
		with urlopen(request, timeout=20) as response:
			return json.loads(response.read().decode("utf-8"))
	except HTTPError as exc:
		details = exc.read().decode("utf-8", errors="replace")
		frappe.throw(frappe._("Provider returned HTTP {0}: {1}").format(exc.code, details[:500]))
	except URLError as exc:
		frappe.throw(frappe._("Could not connect to the provider: {0}").format(exc.reason))
	except Exception as exc:
		frappe.throw(frappe._("Could not read the provider response: {0}").format(exc))


def _extract_model_names(provider_name, response):
	if provider_name == "Google AI Studio":
		models = response.get("models", [])
		return sorted(
			model["name"].removeprefix("models/")
			for model in models
			if "name" in model and "generateContent" in model.get("supportedGenerationMethods", [])
		)

	return sorted(
		model["id"]
		for model in response.get("data", [])
		if isinstance(model, dict) and model.get("id")
	)
