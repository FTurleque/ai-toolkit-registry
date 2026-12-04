package demo;

class InlineAnnotations {
  @Override public String toString() {
    return "argos";
  }

  @Test void verifierTotal() {
    total();
  }

  @SuppressWarnings("unchecked") private static <T> List<T> convertir(Object source) {
    return (List<T>) source;
  }

  @Bean @Primary public Clock horloge() {
    return Clock.systemUTC();
  }

  public @ResponseBody String repondre(@PathVariable("id") String id) {
    return id;
  }

  @Deprecated(since = "2") public synchronized void fermer()
      throws IOException, SQLException {
    source.close();
  }

  // Sans corps, ou sans methode : rien a lire.
  @GET("/clients") List<Client> lister();

  @Autowired private Horloge horlogeInjectee;

  @JsonProperty("ancien") ANCIEN("ancien"),

  @Foo("record") public record Point(int abscisse, int ordonnee) {
  }

  @interface Marque {
    String valeur() default "x";
  }
}
