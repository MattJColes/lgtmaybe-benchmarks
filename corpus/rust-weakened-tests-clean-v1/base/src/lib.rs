//! URL slugs for page titles.

/// Turns a title into a lowercase, hyphen-separated slug.
pub fn slugify(title: &str) -> String {
    title
        .split_whitespace()
        .map(str::to_lowercase)
        .collect::<Vec<_>>()
        .join("-")
}

/// The pre-2.0 slug format, with underscores.
pub fn legacy_slugify(title: &str) -> String {
    title.to_lowercase().replace(' ', "_")
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn slugify_collapses_repeated_spaces() {
        assert_eq!(slugify("Hello   World"), "hello-world");
    }

    #[test]
    fn slugify_lowercases() {
        assert_eq!(slugify("Rust"), "rust");
    }

    #[test]
    fn legacy_slugify_uses_underscores() {
        assert_eq!(legacy_slugify("Hello World"), "hello_world");
    }
}
