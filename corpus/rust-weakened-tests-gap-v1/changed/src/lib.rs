//! URL slugs for page titles.

/// Turns a title into a lowercase, hyphen-separated slug.
pub fn slugify(title: &str) -> String {
    title
        .split_whitespace()
        .map(str::to_lowercase)
        .collect::<Vec<_>>()
        .join("-")
}

/// Whether `slug` is already in the form `slugify` produces.
pub fn is_slug(slug: &str) -> bool {
    slug == slugify(slug)
}

/// The pre-2.0 slug format, with underscores.
pub fn legacy_slugify(title: &str) -> String {
    title.to_lowercase().replace(' ', "_")
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn slugify_lowercases() {
        assert_eq!(slugify("Rust"), "rust");
    }

    #[test]
    fn legacy_slugify_uses_underscores() {
        assert_eq!(legacy_slugify("Hello World"), "hello_world");
    }

    #[test]
    fn is_slug_accepts_only_canonical_slugs() {
        assert!(is_slug("hello-world"));
        assert!(!is_slug("Hello World"));
    }
}
