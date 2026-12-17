import { useCallback, useEffect, useState } from 'react'
import { getPlaces } from '../api/places'

// 저장 장소 목록을 불러온다. (로딩, 에러, 다시 시도)
export function usePlaces() {
  const [places, setPlaces] = useState([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState(null)

  const load = useCallback(async () => {
    setLoading(true)
    setError(null)
    try {
      setPlaces(await getPlaces())
    } catch (e) {
      setError(e.message)
    } finally {
      setLoading(false)
    }
  }, [])

  useEffect(() => {
    load()
  }, [load])

  return { places, loading, error, reload: load }
}
