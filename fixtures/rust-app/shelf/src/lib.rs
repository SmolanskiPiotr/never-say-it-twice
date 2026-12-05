//! Loans of books to members. Days are counted in whole days, UTC.

#[derive(Debug, Clone, PartialEq, Eq)]
pub struct Loan {
    pub book: String,
    pub member: String,
    pub days: u32,
}

#[derive(Debug, PartialEq, Eq)]
pub enum LoanError {
    TooLong(u32),
    Empty,
}

pub const MAX_DAYS: u32 = 28;

pub fn lend(book: &str, member: &str, days: u32) -> Result<Loan, LoanError> {
    if book.trim().is_empty() || member.trim().is_empty() {
        return Err(LoanError::Empty);
    }
    if days > MAX_DAYS {
        return Err(LoanError::TooLong(days));
    }
    Ok(Loan { book: book.trim().to_string(), member: member.trim().to_string(), days })
}

pub fn fine_cents(days_late: u32) -> u32 {
    days_late * 20
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn lends_for_up_to_four_weeks() {
        assert_eq!(lend(" Dune ", "ann", 28).unwrap().book, "Dune");
        assert_eq!(lend("Dune", "ann", 29), Err(LoanError::TooLong(29)));
    }

    #[test]
    fn refuses_empty_names() {
        assert_eq!(lend(" ", "ann", 7), Err(LoanError::Empty));
    }

    #[test]
    fn fines_twenty_cents_a_day() {
        assert_eq!(fine_cents(3), 60);
    }
}
