// Le `>` d'une fleche ne ferme aucune paire : chaque parametre est lu.
fn compose(first: fn(u8) -> u8, second: fn(u8) -> u8, seed: u8) -> u8 {
    let result = second(first(seed));
    result
}

pub fn attempt(job: Box<dyn Fn() -> Result<(), String>>, retries: usize) -> bool {
    (0..retries).any(|_| job().is_ok())
}
