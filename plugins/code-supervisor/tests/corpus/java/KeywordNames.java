package demo;

class KeywordNames {
  public boolean match(String candidat) {
    return motif.matches(candidat);
  }

  KeywordNames and(KeywordNames autre) {
    return autre;
  }

  KeywordNames or(KeywordNames autre) {
    return this;
  }

  static void lambda(int valeur) {
    compter(valeur);
  }

  protected abstract void assert(boolean condition);

  void controler(boolean condition) {
    assert (condition) : "attendu";
    assert condition;
  }
}
