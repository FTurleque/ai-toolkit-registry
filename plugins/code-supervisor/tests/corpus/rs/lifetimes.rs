// L'apostrophe d'une duree de vie n'ouvre pas de litteral : la `)` reste lue.
impl Catalog {
    pub fn name_of(&self, key: &'static str) -> Option<&'static str> {
        self.entries.get(key).copied()
    }

    pub fn len(&self) -> usize {
        self.entries.len()
    }

    pub fn label(kind: &'static str) -> Vec<&'static str> {
        let separator = ')';
        vec![kind, separator]
    }
}

pub fn pick<'a>(source: &'a str, flag: bool) -> Option<&'a str> {
    if flag { Some(source) } else { None }
}

pub fn parse_header(line: &'a str) -> Result<Header<'a>, Error> {
    let escaped = '\'';
    Header::read(line, escaped)
}
