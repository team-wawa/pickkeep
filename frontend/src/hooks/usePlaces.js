import { useCallback, useEffect, useState } from 'react'
import { getPlaces } from '../api/places'

// 저장 장소 목록을 불러온다. (로딩, 에러, 다시 시도)
export function usePlaces() {
  const [places, setPlaces] = useState([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState(null)
  // 한 번이라도 불러왔는지. 다시 불러오는 동안에도 이전 목록을 그대로 쓸 수 있게 (loading 과 따로 둔다)
  const [loaded, setLoaded] = useState(false)

  const load = useCallback(async () => {
    setLoading(true)
    setError(null)
    try {
      setPlaces(await getPlaces())
      setLoaded(true)
    } catch (e) {
      setError(e.message)
    } finally {
      setLoading(false)
    }
  }, [])

  useEffect(() => {
    load()
  }, [load])

  return { places, loading, loaded, error, reload: load }
}
