// La barre d'une expression reguliere n'est pas une division.
function assertShape(text) {
  assert.doesNotMatch(text, /length\s*===\s*1/)
  assert.match(text, /total|count/)
  return /count/.test(text)
}

function markers(raw) {
  const pattern = /n\b/
  switch (typeof /total/) {
    case 'object':
      return raw.split(/count/)
    default:
      return [pattern, !/length/.test(raw)]
  }
}

// Les vraies divisions restent signalees, quel que soit ce qui precede la barre.
function ratioOfCall(items) {
  return items.sum / items.length
}

function ratioOfIndex(rows, count) {
  return rows[0] / count
}

function ratioAcrossLines(subtotal, count) {
  return subtotal
    / count
}

function ratioAfterIncrement(cursor, count) {
  return cursor++ / count
}

function ratioOfWordEndingLikeKeyword(returned, count) {
  return returned / count
}

function ratioOfPropertyNamedLikeKeyword(stats, count) {
  return stats.of / count
}
