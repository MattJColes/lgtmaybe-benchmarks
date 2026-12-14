pub struct Invoice {
    pub customer: String,
    pub days_overdue: u32,
}

/// Delivers a reminder message to a customer.
pub trait Notifier {
    fn notify(&mut self, customer: &str, message: &str);
}

/// Queues reminders as plain-text emails for the mail relay.
#[derive(Default)]
pub struct EmailNotifier {
    pub outbox: Vec<String>,
}

impl Notifier for EmailNotifier {
    fn notify(&mut self, customer: &str, message: &str) {
        self.outbox.push(format!("To: {customer}\n\n{message}"));
    }
}

/// Sends one reminder per invoice more than `grace_days` overdue; returns how many were sent.
pub fn remind_overdue(notifier: &mut dyn Notifier, invoices: &[Invoice], grace_days: u32) -> usize {
    let mut sent = 0;
    for invoice in invoices.iter().filter(|invoice| invoice.days_overdue > grace_days) {
        let message = format!("Your invoice is past due. Days overdue: {}.", invoice.days_overdue);
        notifier.notify(&invoice.customer, &message);
        sent += 1;
    }
    sent
}
