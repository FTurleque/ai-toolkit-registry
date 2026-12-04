bool match(const char* motif) {
  return motif != nullptr;
}

static unsigned int lambda(int valeur) {
  return valeur;
}

bool combiner(bool premier, bool second, bool troisieme) {
  assert(premier);
  if (premier
      and (second or troisieme)) {
    return true;
  }
  premier = second
  or (troisieme);
  return premier and (second);
}
