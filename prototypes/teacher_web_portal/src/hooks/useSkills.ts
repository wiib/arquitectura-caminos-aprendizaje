import { useEffect, useState } from 'react'

import { api } from '../api/client'
import type { CurriculumSkill, SubjectArea, TargetGradeLevel } from '../api/types'

const DEBOUNCE_MS = 300

export interface SkillsState {
  skills: CurriculumSkill[]
  loading: boolean
  error: Error | null
}

/** Busca destrezas en el catálogo curricular con retardo (debounce) sobre el texto escrito. */
export function useSkills(params: {
  subject?: SubjectArea
  gradeLevel?: TargetGradeLevel
  query: string
}): SkillsState {
  const { subject, gradeLevel, query } = params
  const [skills, setSkills] = useState<CurriculumSkill[]>([])
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState<Error | null>(null)

  useEffect(() => {
    let cancelled = false
    const handle = window.setTimeout(() => {
      setLoading(true)
      setError(null)
      api
        .listSkills({ subject, grade_level: gradeLevel, q: query })
        .then((result) => {
          if (!cancelled) setSkills(result)
        })
        .catch((caught) => {
          if (!cancelled) setError(caught as Error)
        })
        .finally(() => {
          if (!cancelled) setLoading(false)
        })
    }, DEBOUNCE_MS)

    return () => {
      cancelled = true
      window.clearTimeout(handle)
    }
  }, [subject, gradeLevel, query])

  return { skills, loading, error }
}
