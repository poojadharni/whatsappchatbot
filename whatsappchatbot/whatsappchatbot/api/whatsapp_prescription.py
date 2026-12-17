
import frappe
from frappe.utils import cint


def on_whatsapp_message_update(doc, method=None):
    """Queue prescription scanning after the attachment is saved."""

    if doc.type != "Incoming":
        return

    if doc.content_type not in ("image", "document"):
        return

    if not doc.attach or not doc.message_id:
        return

    # Avoid processing the same message again.
    if doc.prescription_scan_status in (
        "Pending", "Processing", "Completed"
    ):
        return

    # Check whether a prescription already exists.
    existing = frappe.db.exists(
        "Prescription",
        {"whatsapp_message_id": doc.message_id}
    )

    if existing:
        frappe.db.set_value(
            "WhatsApp Message",
            doc.name,
            {
                "prescription": existing,
                "prescription_scan_status": "Completed"
            },
            update_modified=False
        )
        return

    frappe.db.set_value(
        "WhatsApp Message",
        doc.name,
        "prescription_scan_status",
        "Pending",
        update_modified=False
    )

    frappe.enqueue(
        "whatsappchatbot.whatsappchatbot.api.whatsapp_prescription.process_prescription",
        message_name=doc.name,
        queue="short",
        enqueue_after_commit=True,
        job_name=f"prescription-scan-{doc.name}"
    )


def process_prescription(message_name):
    """Scan WhatsApp attachment and create a Prescription."""

    message = frappe.get_doc("WhatsApp Message", message_name)

    if message.type != "Incoming" or not message.attach:
        return

    if message.prescription_scan_status == "Completed":
        return

    message_id = message.message_id

    try:
        frappe.db.set_value(
            "WhatsApp Message",
            message_name,
            "prescription_scan_status",
            "Processing",
            update_modified=False
        )

        # Duplicate prevention.
        existing = frappe.db.exists(
            "Prescription",
            {"whatsapp_message_id": message_id}
        )

        if existing:
            frappe.db.set_value(
                "WhatsApp Message",
                message_name,
                {
                    "prescription": existing,
                    "prescription_scan_status": "Completed"
                },
                update_modified=False
            )
            return

        # Call your existing AI scanning API.
        from whatsappchatbot.whatsappchatbot.api.ai_scan import (
            scan_uploaded_file,
            _normalize_prescription_details
        )

        result = scan_uploaded_file(
            file_url=message.attach,
            save_prescription=0
        )

        if not result.get("success"):
            frappe.throw("AI prescription scanning failed.")

        details = _normalize_prescription_details(
            result.get("details", {})
        )

        if not isinstance(details, dict):
            frappe.throw("Invalid prescription scan response.")

        # Create Prescription document.
        prescription = frappe.new_doc("Prescription")

        prescription.patient_name = details.get("patient_name")
        prescription.age = cint(details.get("age") or 0) or None
        prescription.phone_number = (
            details.get("phone_number") or message.get("from")
        )
        prescription.prescription_date = details.get(
            "prescription_date"
        )
        prescription.allergies = details.get("allergies")
        prescription.physician_name = details.get("physician_name")

        prescription.prescription_image = message.attach
        prescription.scan_status = "Completed"
        prescription.status = "Pending"

        prescription.source = "WhatsApp"
        prescription.whatsapp_number = message.get("from")
        prescription.whatsapp_message_id = message_id
        prescription.whatsapp_account = message.whatsapp_account
        prescription.whatsapp_status = "Completed"

        for medicine in details.get("medicines", []):
            if not medicine.get("medicine_name"):
                continue

            prescription.append(
                "medicines",
                {
                    "medicine_name": medicine.get("medicine_name"),
                    "dosage": medicine.get("dosage"),
                    "frequency": medicine.get("frequency"),
                    "duration": medicine.get("duration")
                }
            )

        prescription.insert(ignore_permissions=True)

        # Link the WhatsApp message to its prescription.
        frappe.db.set_value(
            "WhatsApp Message",
            message_name,
            {
                "prescription": prescription.name,
                "prescription_scan_status": "Completed"
            },
            update_modified=False
        )

        frappe.db.commit()

        frappe.logger("whatsapp_prescription").info(
            f"Prescription {prescription.name} created "
            f"from WhatsApp message {message_id}"
        )

    except Exception:
        frappe.db.rollback()

        frappe.db.set_value(
            "WhatsApp Message",
            message_name,
            "prescription_scan_status",
            "Failed",
            update_modified=False
        )

        frappe.log_error(
            frappe.get_traceback(),
            f"WhatsApp Prescription Scan Failed: {message_name}"
        )
        raise

