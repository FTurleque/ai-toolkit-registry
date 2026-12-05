// Le `>` de `->` ne referme pas un generique : `retry` reste lu.
class LambdaComparisons {
    void lancer(int limit) {
        retry(Tries < limit, essai -> {
            relancer(essai);
        });
    }
}
