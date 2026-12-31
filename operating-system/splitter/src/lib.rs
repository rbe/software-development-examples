// Splits a text into normalized words, the same ones as python_split() in text.py.
use std::{ptr, slice, str};

use caseless::Caseless;
use unicode_normalization::UnicodeNormalization;
use unicode_properties::{GeneralCategoryGroup as Group, UnicodeGeneralCategory};

// Python also separates words at four old control characters.
fn is_space(c: char) -> bool {
    c.is_whitespace() || ('\u{1c}'..='\u{1f}').contains(&c)
}

fn normalize(part: &str) -> String {
    part.nfc().default_case_fold().collect()
}

// Cuts both ends until a letter or a digit comes. A mark, such as an accent, may be the last one.
fn trim(part: &str) -> &str {
    let inside = |c: char| matches!(c.general_category_group(), Group::Letter | Group::Number);
    let mark = |c: char| c.general_category_group() == Group::Mark;
    part.trim_start_matches(|c| !inside(c))
        .trim_end_matches(|c| !inside(c) && !mark(c))
}

// Each word is followed by the end of a line.
fn split(text: &str) -> String {
    let mut words = String::with_capacity(text.len());
    for part in text.split(is_space) {
        let start = words.len();
        if part.is_ascii() {
            words.push_str(part.trim_matches(|c: char| !c.is_ascii_alphanumeric()));
            words[start..].make_ascii_lowercase();
        } else {
            words.push_str(trim(&normalize(part)));
        }
        if words.len() > start {
            words.push('\n');
        }
    }
    words
}

// From here on, C and Python can call in.
#[repr(C)]
pub struct Words {
    start: *mut u8,
    length: usize,
}

/// Returns the words of a text, or a null pointer if it is not valid UTF-8.
///
/// # Safety
/// `start` must point to `length` bytes that nobody changes during the call.
/// The result must be given to `splitter_free` once, and not used afterwards.
#[unsafe(no_mangle)]
pub unsafe extern "C" fn splitter_split(start: *const u8, length: usize) -> Words {
    // SAFETY: the caller promises that these bytes exist.
    let bytes = unsafe { slice::from_raw_parts(start, length) };
    let Ok(text) = str::from_utf8(bytes) else {
        return Words {
            start: ptr::null_mut(),
            length: 0,
        };
    };
    let words = split(text).into_boxed_str();
    Words {
        length: words.len(),
        start: Box::into_raw(words).cast(),
    }
}

/// Gives the memory of a result back.
///
/// # Safety
/// `words` must come from `splitter_split`, with a pointer that is not null.
#[unsafe(no_mangle)]
pub unsafe extern "C" fn splitter_free(words: Words) {
    let bytes = ptr::slice_from_raw_parts_mut(words.start, words.length);
    // SAFETY: the caller promises that this memory came from splitter_split.
    drop(unsafe { Box::from_raw(bytes) });
}
