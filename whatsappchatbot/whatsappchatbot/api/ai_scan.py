# Copyright (c) 2026, pooja and contributors
# For license information, please see license.txt

import base64
import json
import mimetypes
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

import frappe
from frappe.utils import cint

MAX_FILE_SIZE = 20 * 1024 * 1024
DEFAULT_PROMPT = (
	"Read the uploaded image as a medical prescription and return only a valid JSON object "
	"with these fields: patient_name, age, phone_number, prescription_date, allergies, "
	"physician_name, and medicines. Set prescription_date to YYYY-MM-DD when it is readable. "
	"medicines must be an array of objects with medicine_name, dosage, frequency, and "
	"duration. Preserve the text where possible and use null for values that cannot be read. "
	"Do not invent missing information."
)


@frappe.whitelist()
def get_ai_scan_status():
	"""Return non-sensitive configuration information for API connectivity checks."""
	providers = frappe.get_all(
		"AI Model Provider",
		filters={"enabled": 1},
		fields=["provider_name", "model_name", "default_provider"],
		order_by="default_provider desc, modified desc",
	)
	return {
		"success": True,
		"service": "ai_file_scan",
		"providers": providers,
		"ready": bool(providers and providers[0].model_name),
	}


@frappe.whitelist()
def scan_uploaded_file(
	prompt=None,
	provider_name=None,
	file_url=None,
	file_data=None,
	filename=None,
	mime_type=None,
	save_prescription=1,
):
	"""Scan an uploaded WhatsApp image or document with the configured AI provider."""
	content, detected_filename, detected_mime_type = _read_input_file(
		file_url=file_url,
		file_data=file_data,
		filename=filename,
		mime_type=mime_type,
	)
	provider = _get_provider(provider_name)
	model = provider.model_name
	if not model:
		frappe.throw(frappe._("Select a model in AI Model Provider before scanning files."))

	filename = detected_filename or "uploaded-file"
	mime_type = detected_mime_type or mimetypes.guess_type(filename)[0] or "application/octet-stream"
	user_prompt = prompt or DEFAULT_PROMPT

	if provider.provider_name == "Google AI Studio":
		response_text = _scan_with_gemini(provider, model, content, mime_type, user_prompt)
	elif provider.provider_name in {"OpenAI", "OpenRouter", "Groq", "OpenCode Agent"}:
		response_text = _scan_with_openai_compatible(
			provider, model, content, filename, mime_type, user_prompt
		)
	else:
		frappe.throw(
			frappe._("File scanning is not supported for provider {0}.").format(
				provider.provider_name or "(empty)"
			)
		)

	details = _parse_json_response(response_text)
	prescription_name = None
	prescription_image = None
	if cint(save_prescription):
		prescription_name, prescription_image = _save_prescription(
			details, content=content, filename=filename
		)

	return {
		"success": True,
		"provider": provider.provider_name,
		"model": model,
		"filename": filename,
		"mime_type": mime_type,
		"details": details,
		"raw_text": response_text,
		"prescription_name": prescription_name,
		"prescription_image": prescription_image,
	}


def _get_provider(provider_name=None):
	filters = {"enabled": 1}
	if provider_name:
		filters["provider_name"] = provider_name

	providers = frappe.get_all(
		"AI Model Provider",
		filters=filters,
		fields=["name"],
		order_by="default_provider desc, modified desc",
		limit=1,
	)
	if not providers:
		frappe.throw(frappe._("No enabled AI provider is configured."))
	return frappe.get_doc("AI Model Provider", providers[0].name)


def _read_input_file(file_url=None, file_data=None, filename=None, mime_type=None):
    # Website/API upload: request context may not exist in background jobs.
    try:
        request = frappe.request
        uploaded_file = getattr(request, "files", {}).get("file")
    except (RuntimeError, AttributeError):
        uploaded_file = None

    if uploaded_file:
        content = uploaded_file.stream.read()
        return _validate_file(content, uploaded_file.filename, uploaded_file.mimetype)

    if file_data:
        try:
            content = base64.b64decode(file_data, validate=True)
        except (ValueError, TypeError) as exc:
            frappe.throw(
                frappe._("file_data must be valid base64: {0}").format(exc)
            )
        return _validate_file(content, filename, mime_type)

    if file_url:
        if file_url.startswith(("/private/files/", "/files/")):
            return _read_local_frappe_file(file_url, filename, mime_type)

        if not file_url.startswith("https://"):
            frappe.throw(frappe._("file_url must use HTTPS."))

        try:
            with urlopen(
                Request(file_url, headers={"Accept": "*/*"}),
                timeout=30
            ) as response:
                content = response.read(MAX_FILE_SIZE + 1)
                response_type = response.headers.get_content_type()
        except (HTTPError, URLError) as exc:
            frappe.throw(
                frappe._("Could not download file_url: {0}").format(exc)
            )

        return _validate_file(content, filename, mime_type or response_type)

    frappe.throw(
        frappe._("Upload a file using the file field, file_data, or file_url.")
    )


def _read_local_frappe_file(file_url, filename=None, mime_type=None):
	parts = [part for part in file_url.split("/") if part]
	if parts[0] == "private" and len(parts) >= 3 and parts[1] == "files":
		file_path = Path(frappe.get_site_path("private", "files", *parts[2:])).resolve()
		files_root = Path(frappe.get_site_path("private", "files")).resolve()
	elif parts[0] == "files" and len(parts) >= 2:
		file_path = Path(frappe.get_site_path("public", "files", *parts[1:])).resolve()
		files_root = Path(frappe.get_site_path("public", "files")).resolve()
	else:
		frappe.throw(frappe._("Invalid Frappe file path."))

	if files_root not in file_path.parents:
		frappe.throw(frappe._("Invalid Frappe file path."))
	if not file_path.is_file():
		frappe.throw(frappe._("File not found: {0}").format(file_url))

	return _validate_file(file_path.read_bytes(), filename or file_path.name, mime_type)


def _validate_file(content, filename, mime_type):
	if not content:
		frappe.throw(frappe._("The uploaded file is empty."))
	if len(content) > MAX_FILE_SIZE:
		frappe.throw(frappe._("Files larger than 20 MB are not supported."))
	filename = filename or "uploaded-file"
	mime_type = mime_type or mimetypes.guess_type(filename)[0] or "application/octet-stream"
	return content, filename, mime_type


def _save_prescription(details, content, filename):
	if not isinstance(details, dict):
		frappe.throw(frappe._("The AI response must be a JSON object to save a Prescription."))

	details = _normalize_prescription_details(details)
	medicines = details["medicines"]
	has_prescription_data = any(
		_get_detail(details, *keys)
		for keys in (
			("patient_name",),
			("age",),
			("phone_number",),
			("prescription_date",),
			("allergies",),
			("physician_name",),
		)
	) or any(isinstance(item, dict) and _get_detail(item, "medicine_name") for item in medicines)
	if not has_prescription_data:
		frappe.throw(frappe._("The scan did not return prescription details that can be saved."))

	doc = frappe.new_doc("Prescription")
	doc.patient_name = details.get("patient_name")
	age = _get_detail(details, "age", "patient_age", "patientAge")
	doc.age = cint(age) if age not in (None, "") else None
	doc.phone_number = details.get("phone_number")
	doc.prescription_date = _get_prescription_date(details.get("prescription_date"))
	doc.allergies = details.get("allergies")
	doc.physician_name = details.get("physician_name")
	doc.scan_status = "Completed"
	doc.status = "Pending"

	for medicine in medicines:
		if not isinstance(medicine, dict):
			continue
		medicine_name = _get_detail(
			medicine, "medicine_name", "medicineName", "name", "medicine", "drug_name", "medication_name"
		)
		if not medicine_name:
			continue
		doc.append(
			"medicines",
			{
				"medicine_name": medicine_name,
				"dosage": _get_detail(medicine, "dosage", "dose", "strength"),
				"frequency": _get_detail(medicine, "frequency", "when", "instructions"),
				"duration": _get_detail(medicine, "duration", "days"),
			},
		)

	doc.insert()
	from frappe.utils.file_manager import save_file

	file_doc = save_file(
		filename,
		content,
		"Prescription",
		doc.name,
		is_private=1,
		df="prescription_image",
	)
	doc.db_set("prescription_image", file_doc.file_url)
	return doc.name, file_doc.file_url


def _get_detail(data, *keys):
	value = _get_raw_detail(data, *keys)
	return value if value not in (None, "") and not isinstance(value, (dict, list)) else None


def _get_raw_detail(data, *keys):
	if not isinstance(data, dict):
		return None
	values = {_normalize_key(key): value for key, value in data.items()}
	for key in keys:
		value = values.get(_normalize_key(key))
		if value not in (None, ""):
			return value
	return None


def _normalize_prescription_details(details):
	patient = _get_raw_detail(details, "patient_information", "patient_info", "patient_details")
	if not isinstance(patient, dict):
		patient = details.get("patient") if isinstance(details.get("patient"), dict) else {}
	physician = _get_raw_detail(
		details,
		"physician_information",
		"physician_details",
		"physician",
		"doctor_details",
		"doctor",
		"prescriber",
		"prescribing_physician",
	)
	if not isinstance(physician, dict):
		physician = {}

	def find_value(keys, *sources):
		for source in sources:
			value = _get_detail(source, *keys)
			if value is not None:
				return value
		return None

	medicine_rows = None
	for key in (
		"medicines",
		"medications",
		"items",
		"prescribed_medications",
		"prescription_items",
		"list_of_prescribed_medications",
	):
		value = _get_raw_detail(details, key)
		if value:
			medicine_rows = value
			break
	if not isinstance(medicine_rows, list):
		medicine_rows = []

	medicines = []
	for row in medicine_rows:
		if not isinstance(row, dict):
			continue
		medicine_name = _get_detail(
			row, "medicine_name", "medication_name", "drug_name", "medicine", "medication", "name"
		)
		if not medicine_name:
			continue
		medicines.append(
			{
				"medicine_name": medicine_name,
				"dosage": _get_detail(row, "dosage", "dose", "strength"),
				"frequency": _get_detail(row, "frequency", "when", "instructions"),
				"duration": _get_detail(row, "duration", "days"),
			}
		)

	return {
		"patient_name": find_value(
			("patient_name", "patient_full_name", "full_name", "name", "patient"), details, patient
		),
		"age": find_value(("age", "patient_age"), details, patient),
		"phone_number": find_value(
			("phone_number", "phone", "mobile_number", "mobile", "telephone"), details, patient
		),
		"prescription_date": find_value(
			("prescription_date", "date_prescribed", "date"), details
		),
		"allergies": find_value(("allergies", "allergy"), details, patient),
		"physician_name": find_value(
			("physician_name", "doctor_name", "physician", "doctor", "prescriber"), details
		)
		or _get_detail(physician, "physician_name", "doctor_name", "name"),
		"medicines": medicines,
	}


def _normalize_key(value):
	return "_".join("".join(char.lower() if char.isalnum() else " " for char in str(value)).split())


def _get_prescription_date(value):
	if not value:
		return None
	try:
		return frappe.utils.getdate(value)
	except (TypeError, ValueError, frappe.ValidationError):
		return None


def _scan_with_gemini(provider, model, content, mime_type, prompt):
	base_url = (provider.api_base_url or "https://generativelanguage.googleapis.com/v1beta").rstrip("/")
	url = f"{base_url}/models/{model}:generateContent?{urlencode({'key': provider.api_key})}"
	payload = {
		"contents": [
			{
				"parts": [
					{"text": prompt},
					{
						"inlineData": {
							"mimeType": mime_type,
							"data": base64.b64encode(content).decode("ascii"),
						},
					},
				]
			}
		]
	}
	response = _post_json(url, payload)
	return "".join(
		part.get("text", "")
		for candidate in response.get("candidates", [])
		for part in candidate.get("content", {}).get("parts", [])
	)


def _scan_with_openai_compatible(provider, model, content, filename, mime_type, prompt):
	base_url = (provider.api_base_url or "").rstrip("/")
	defaults = {
		"OpenAI": "https://api.openai.com/v1",
		"OpenRouter": "https://openrouter.ai/api/v1",
		"Groq": "https://api.groq.com/openai/v1",
		"OpenCode Agent": "http://localhost:4096/v1",
	}
	base_url = base_url or defaults[provider.provider_name]
	data_url = f"data:{mime_type};base64,{base64.b64encode(content).decode('ascii')}"

	if mime_type == "application/pdf" and provider.provider_name == "OpenAI":
		payload = {
			"model": model,
			"input": [
				{
					"role": "user",
					"content": [
						{"type": "input_text", "text": prompt},
						{"type": "input_file", "filename": filename, "file_data": data_url},
					],
				}
			],
		}
		response = _post_json(f"{base_url}/responses", payload, provider.api_key)
		return response.get("output_text", "")

	if not mime_type.startswith("image/"):
		frappe.throw(
			frappe._(
				"Provider {0} supports image scanning. PDF scanning through this provider "
				"is supported only for OpenAI."
			).format(provider.provider_name)
		)

	payload = {
		"model": model,
		"temperature": 0,
		"messages": [
			{
				"role": "user",
				"content": [
					{"type": "text", "text": prompt},
					{"type": "image_url", "image_url": {"url": data_url}},
				],
			}
		],
	}
	response = _post_json(f"{base_url}/chat/completions", payload, provider.api_key)
	return response.get("choices", [{}])[0].get("message", {}).get("content", "")


def _post_json(url, payload, api_key=None):
	headers = {"Accept": "application/json", "Content-Type": "application/json"}
	if api_key:
		headers["Authorization"] = f"Bearer {api_key}"
	request = Request(
		url,
		data=json.dumps(payload).encode("utf-8"),
		headers=headers,
		method="POST",
	)
	try:
		with urlopen(request, timeout=90) as response:
			return json.loads(response.read().decode("utf-8"))
	except HTTPError as exc:
		details = exc.read().decode("utf-8", errors="replace")
		frappe.throw(frappe._("AI provider returned HTTP {0}: {1}").format(exc.code, details[:1000]))
	except URLError as exc:
		frappe.throw(frappe._("Could not connect to the AI provider: {0}").format(exc.reason))


def _parse_json_response(response_text):
	cleaned = response_text.strip()
	if cleaned.startswith(chr(96) * 3):
		cleaned = cleaned[3:]
		if cleaned.endswith(chr(96) * 3):
			cleaned = cleaned[:-3]
		cleaned = cleaned.removeprefix("json").strip()
	try:
		return json.loads(cleaned)
	except (TypeError, json.JSONDecodeError):
		return {"text": response_text}
