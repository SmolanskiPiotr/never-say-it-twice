//! The old CSV importer. It targeted the v1 schema, which is gone.

pub fn import(line: &str) -> shelf_v1::Loan {
    shelf_v1::Loan::parse(line)
}
