// Sans point-virgule : un appel seul sur sa ligne n'est pas une fonction.
function ratio(items) {
  return sum(items) / items.length
}

function next(a) {
  return a
}

async function publish(queue) {
  await flush(queue)
  notify({ queue })
  if (queue.length) {
    queue.pop()
  }
  schedule(() => next(queue))
  queue.sort(byName)
}

function defer(task) {
  enqueue(task)
  const later = value => value
  register(function () {
    return later(task)
  })
  while (task.pending) {
    task.step()
  }
}

// Fonctions reelles : toutes restent vues.
function onSeparateLine(first,
                        second)
{
  return first + second
}

const store = {
  read(key) {
    return this.values[key]
  },
}

useEffect(() => {
  refresh(store)
})

watch(source(store), async (value) => {
  await publish(value)
})

// Ternaire : l'appel avant le `:` n'est pas une fonction.
function choose(items) {
  return items.ready ? sum(items) : items.fallback
}

function afterTernary(a) {
  return a
}
