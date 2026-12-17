frappe.pages['prescription-dashboard'].on_page_load = function (wrapper) {
	const page = frappe.ui.make_app_page({
		parent: wrapper,
		single_column: true,
	});
	page.page_head.hide();

	$('<iframe>', {
		src: '/assets/whatsappchatbot/frontend/index.html#/',
		title: __('Prescription Dashboard'),
		css: {
			display: 'block',
			width: '100%',
			height: 'calc(100vh - 60px)',
			border: '0',
		},
	}).appendTo(page.main);
};
