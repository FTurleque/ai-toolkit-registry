// Un rappel d'un objet d'options reste mesure jusqu'a sa fin : la `{` d'un chainage n'est pas son corps.
export function load(id: string) {
  return request({
    url: id,
    onProgress: step => {
      report(step)
    },
  }).then(response => {
    cache.set(id, response)
    return response
  })
}

export async function retried() {
  await withRetry({
    onRetry: () => {
      count()
    },
  }).then(() => {
    done()
  });
}
