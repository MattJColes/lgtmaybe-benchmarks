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
    fn is_slug_accepts_only_canonical_slugs() {
        assert!(is_slug("hello-world"));
        assert!(!is_slug("Hello World"));
    }
}
