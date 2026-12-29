// Signs a file, and checks the signature.
use ed25519_dalek::{Signature, Signer, SigningKey, VerifyingKey};
use std::error::Error;
use std::fs::{self, File};
use std::io::Write;

fn main() -> Result<(), Box<dyn Error>> {
    let words: Vec<String> = std::env::args().skip(1).collect();
    let words: Vec<&str> = words.iter().map(String::as_str).collect();
    match words[..] {
        ["new", name] => new_pair(name),
        ["sign", file, name] => sign(file, name),
        ["check", file, name] => check(file, name),
        _ => Err("usage: sign new NAME | sign sign FILE NAME | sign check FILE NAME".into()),
    }
}

/// Makes NAME.key, which stays secret, and NAME.pub, which everybody may have.
fn new_pair(name: &str) -> Result<(), Box<dyn Error>> {
    let mut secret = [0; 32];
    getrandom::fill(&mut secret)?;
    let private = SigningKey::from_bytes(&secret);
    private_file(&format!("{name}.key"))?.write_all(&private.to_bytes())?;
    fs::write(format!("{name}.pub"), private.verifying_key().to_bytes())?;
    Ok(())
}

/// Opens a new file that only this account can read. It never replaces an old key.
fn private_file(path: &str) -> std::io::Result<File> {
    let mut options = File::options();
    options.write(true).create_new(true);
    #[cfg(unix)]
    std::os::unix::fs::OpenOptionsExt::mode(&mut options, 0o600);
    options.open(path)
}

fn sign(file: &str, name: &str) -> Result<(), Box<dyn Error>> {
    let secret: [u8; 32] = fs::read(format!("{name}.key"))?[..].try_into()?;
    let signature = SigningKey::from_bytes(&secret).sign(&fs::read(file)?);
    fs::write(format!("{file}.sig"), signature.to_bytes())?;
    Ok(())
}

fn check(file: &str, name: &str) -> Result<(), Box<dyn Error>> {
    let public: [u8; 32] = fs::read(format!("{name}.pub"))?[..].try_into()?;
    let signature = Signature::from_slice(&fs::read(format!("{file}.sig"))?)?;
    let fits = VerifyingKey::from_bytes(&public)?.verify_strict(&fs::read(file)?, &signature);
    if fits.is_err() {
        return Err(format!("{file}: changed, or not signed by {name}").into());
    }
    println!("{file}: signed by {name}, unchanged");
    Ok(())
}
