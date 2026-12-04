impl Filtre {
    pub fn and(self, autre: Filtre) -> Filtre {
        autre
    }

    fn or(self, autre: Filtre) -> Filtre {
        self
    }
}

fn lambda(valeur: i32) -> i32 {
    valeur
}

fn classer(gauche: bool, droite: bool) -> u8 {
    match (gauche, droite) {
        (true, _) => 1,
        _ => 0,
    }
}

fn choisir(valeur: i32) -> u8 {
    assert!(valeur > 0);
    match(valeur) {
        1 => 1,
        _ => 0,
    }
}
