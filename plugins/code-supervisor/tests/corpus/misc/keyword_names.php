<?php
class Filtre {
  public function match($candidat) {
    return $candidat;
  }

  public function and($autre) {
    return $autre;
  }

  public function classer($valeur) {
    $rang = match ($valeur) {
      1 => 'premier',
      default => 'autre',
    };
    echo match ($rang) {
      'premier' => 'a',
    };
    $rang or die("vide");
    return match ($rang) {
      'premier' => 1,
    };
  }
}
