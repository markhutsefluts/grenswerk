app_name = "grenswerk"
app_title = "Grenswerk"
app_publisher = "Grenswerk contributors"
app_description = (
	"Placements, legal deadlines and expiring documents for staffing agencies in the Netherlands and Germany"
)
app_license = "gpl-3.0"

required_apps = ["frappe/hrms"]

after_install = "grenswerk.install.after_install"
after_migrate = "grenswerk.install.after_install"

scheduler_events = {
	"daily": ["grenswerk.herinneringen.send_reminders"],
}
