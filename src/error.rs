use serde_json::Error as SerdeError;
use regex::Error as RegexError;
use std::fmt;
use std::error;

#[derive(Debug)]
pub enum TransducerError {
    Parse(SerdeError),
    Compilation(RegexError),
    Invalid(String)
}


impl fmt::Display for TransducerError {
    fn fmt(&self, f: &mut fmt::Formatter) -> fmt::Result {
        match self {
            TransducerError::Parse(sym) =>
                write!(f, "failed to parse JSON {sym}"),
            TransducerError::Compilation(regex_err) =>
                write!(f, "failed to compile regex: {regex_err}"),
            TransducerError::Invalid(msg) =>
                write!(f, "invalid input provided: {msg}"),
        }
    }
}

impl error::Error for TransducerError {
    fn source(&self) -> Option<&(dyn error::Error + 'static)> {
        match self {
            TransducerError::Parse(e) => Some(e),
            TransducerError::Compilation(e) => Some(e),
            TransducerError::Invalid(_) => None,
        }
    }
}

impl From<SerdeError> for TransducerError {
    fn from(err: SerdeError) -> TransducerError {
        TransducerError::Parse(err)
    }
}

impl From<RegexError> for TransducerError {
    fn from(err: RegexError) -> TransducerError {
        TransducerError::Compilation(err)
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use std::error::Error;

    #[test]
    fn invalid_error_display_and_source() {
        let err = TransducerError::Invalid("əː".to_string());
        assert_eq!(err.to_string(), "invalid input provided: əː");
        assert!(err.source().is_none());
    }

    #[test]
    fn from_serde_and_regex_errors() {
        let json_err = serde_json::from_str::<serde_json::Value>("{bad").unwrap_err();
        let err: TransducerError = json_err.into();
        assert!(matches!(err, TransducerError::Parse(_)));
        assert!(err.source().is_some());

        let regex_err = regex::Regex::new("[unclosed").unwrap_err();
        let err: TransducerError = regex_err.into();
        assert!(matches!(err, TransducerError::Compilation(_)));
        assert!(err.source().is_some());
    }
}
