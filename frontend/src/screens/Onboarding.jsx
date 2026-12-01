import { h } from 'preact'
import { useState, useEffect, useRef } from 'preact/hooks'
import { setScreen, markScreenReady, user } from '../app.jsx'
import { api } from '../api.js'
import { Logo } from '../components/Logo.jsx'

const TASTE_CATEGORIES = [
  { key: 'music', label: 'Music', hint: 'Artists, genres, albums, songs' },
  { key: 'movies', label: 'Movies', hint: 'Films, directors, franchises' },
  { key: 'books', label: 'Books', hint: 'Authors, series, genres' },
  { key: 'tv_shows', label: 'TV Shows', hint: 'Series, streaming shows' },
  { key: 'podcasts', label: 'Podcasts', hint: 'Shows, hosts, topics' },
  { key: 'games', label: 'Games', hint: 'Video games, board games' },
  { key: 'food', label: 'Food & Drink', hint: 'Cuisines, dishes, restaurants' },
  { key: 'travel', label: 'Travel', hint: 'Destinations, trip styles' },
  { key: 'hobbies', label: 'Hobbies', hint: 'Activities, crafts, interests' },
  { key: 'values', label: 'Values', hint: 'What matters to you' },
]

const WEIGHT_OPTIONS = [
  { value: 1, label: 'Nice to have' },
  { value: 2, label: 'Somewhat important' },
  { value: 3, label: 'Important' },
  { value: 4, label: 'Very important' },
  { value: 5, label: 'Essential' },
]

export default function Onboarding() {
  const [currentStep, setCurrentStep] = useState(0)
  const [saving, setSaving] = useState(false)
  const [error, setError] = useState('')
  const [isTransitioning, setIsTransitioning] = useState(false)
  const [transitionDirection, setTransitionDirection] = useState('forward')
  const steps = ['about', 'photos', 'tastes', 'emotional']
  const [formData, setFormData] = useState({
    about: { first_name: '', bio: '' },
    photos: [],
    tastes: {},
    emotional: { easy_situations: [], hard_situations: [] },
  })
  const [tasteInputs, setTasteInputs] = useState({})
  const [tasteWeights, setTasteWeights] = useState({})
  const [easyInput, setEasyInput] = useState('')
  const [hardSituations, setHardSituations] = useState([{ situation: '', trait_rating: 3, what_helps: '' }])
  const fileInputRef = useRef(null)

  useEffect(() => {
    markScreenReady()
    loadProfile()
  }, [])

  // Debug: expose formData to window for E2E tests
  useEffect(() => {
    if (typeof window !== 'undefined') {
      window.__formData = formData
    }
  }, [formData])

  const loadProfile = async () => {
    try {
      const profile = await api.profile.get()
      if (profile) {
        const tastes = {}
        TASTE_CATEGORIES.forEach(cat => {
          if (profile[cat.key]?.items?.length) {
            tastes[cat.key] = profile[cat.key].items.map((item, i) => ({
              name: item,
              weight: profile[cat.key]?.weights?.[item] || 3,
            }))
          }
        })
        const emotional = await api.emotional.get()
        setFormData(prev => ({
          ...prev,
          about: { ...prev.about, first_name: profile.first_name || prev.about.first_name, bio: profile.bio || '' },
          tastes,
          emotional: {
            easy_situations: emotional?.easy_situations || [],
            hard_situations: emotional?.hard_situations || [],
          },
        }))
        if (emotional?.hard_situations?.length) {
          setHardSituations(emotional.hard_situations)
        }
      }
    } catch (e) {
      console.log('No existing profile')
    }
  }

  const updateFormData = (step, data) => {
    setFormData(prev => ({ ...prev, [step]: { ...prev[step], ...data } }))
  }

  const handleNext = async () => {
    if (currentStep === 0 && !formData.about.first_name.trim()) {
      setError('Please enter your name')
      return
    }
    if (currentStep < steps.length - 1) {
      setTransitionDirection('forward')
      setIsTransitioning(true)
      setTimeout(() => {
        setCurrentStep(currentStep + 1)
        setError('')
        setTimeout(() => setIsTransitioning(false), 150)
      }, 150)
    } else {
      await saveOnboarding()
    }
  }

  const handleBack = () => {
    if (currentStep > 0) {
      setTransitionDirection('backward')
      setIsTransitioning(true)
      setTimeout(() => {
        setCurrentStep(currentStep - 1)
        setError('')
        setTimeout(() => setIsTransitioning(false), 150)
      }, 150)
    }
  }

  const addTasteTag = (category, name, weight) => {
    console.log('[Onboarding] addTasteTag called:', { category, name, weight })
    setFormData(prev => {
      const catItems = prev.tastes[category] || []
      if (catItems.find(t => t.name === name)) return prev
      return { ...prev, tastes: { ...prev.tastes, [category]: [...catItems, { name, weight: parseInt(weight) }] } }
    })
    setTasteInputs(prev => ({ ...prev, [category]: '' }))
  }

  const removeTasteTag = (category, name) => {
    setFormData(prev => ({
      ...prev,
      tastes: { ...prev.tastes, [category]: (prev.tastes[category] || []).filter(t => t.name !== name) }
    }))
  }

  const addEasyTag = (name) => {
    if (!name.trim()) return
    setFormData(prev => ({
      ...prev,
      emotional: { ...prev.emotional, easy_situations: [...new Set([...prev.emotional.easy_situations, name.trim()])] }
    }))
    setEasyInput('')
  }

  const removeEasyTag = (name) => {
    setFormData(prev => ({
      ...prev,
      emotional: { ...prev.emotional, easy_situations: prev.emotional.easy_situations.filter(s => s !== name) }
    }))
  }

  const addHardSituation = () => {
    setHardSituations([...hardSituations, { situation: '', trait_rating: 3, what_helps: '' }])
  }

  const updateHardSituation = (index, field, value) => {
    setHardSituations(prev => prev.map((hs, i) => i === index ? { ...hs, [field]: value } : hs))
  }

  const removeHardSituation = (index) => {
    setHardSituations(prev => prev.filter((_, i) => i !== index))
  }

  const handlePhotoUpload = (e) => {
    Array.from(e.target.files).forEach(file => {
      if (file.type.startsWith('image/')) {
        const reader = new FileReader()
        reader.onload = (ev) => {
          setFormData(prev => ({ ...prev, photos: [...prev.photos, ev.target.result] }))
        }
        reader.readAsDataURL(file)
      }
    })
    if (fileInputRef.current) fileInputRef.current.value = ''
  }

  const removePhoto = (index) => {
    setFormData(prev => ({ ...prev, photos: prev.photos.filter((_, i) => i !== index) }))
  }

  const saveOnboarding = async () => {
    setSaving(true)
    setError('')
    try {
      console.log('=== saveOnboarding START ===')
      console.log('onboardingData:', JSON.stringify({
        about: formData.about,
        tastes: formData.tastes,
        emotional: formData.emotional,
        hardSituations: hardSituations
      }))

      // Update profile (about)
      console.log('[1] Calling api.profile.create...')
      await api.profile.create({
        first_name: formData.about.first_name.trim(),
        bio: formData.about.bio.trim(),
      })
      console.log('[2] Profile created')

      // Save tastes
      console.log('[3] Starting taste loop...')
      const tasteEntries = Object.entries(formData.tastes)
      console.log('[3a] Taste entries:', tasteEntries.map(e => e[0]))
      for (const [category, items] of tasteEntries) {
        console.log(`[4] Saving taste category: ${category}`)
        try {
          const updateData = {
            [category]: {
              items: items.map(i => i.name),
              weights: Object.fromEntries(items.map(i => [i.name, i.weight])),
            }
          }
          console.log(`[4x] About to call api.profile.update for ${category}`)
          const updatePromise = api.profile.update(updateData)
          console.log(`[4xx] Got promise:`, updatePromise)
          const result = await updatePromise
          console.log(`[4y] api.profile.update returned for ${category}:`, result)
          console.log(`[4a] Saved taste category: ${category}`)
        } catch (tasteErr) {
          console.error(`[4b] ERROR saving taste ${category}:`, tasteErr)
          console.error(`[4b] Error stack:`, tasteErr.stack)
          throw tasteErr
        }
      }
      console.log('[5] All tastes saved - about to save emotional')

      // Save emotional
      console.log('[6] Preparing emotional data...')
      const emotionalData = {
        easy_situations: formData.emotional.easy_situations,
        hard_situations: hardSituations.filter(h => h.situation.trim()).map(h => ({
          situation: h.situation.trim(),
          trait_rating: h.trait_rating,
          what_helps: h.what_helps.trim() || 'N/A',
        })),
      }
      console.log('[6a] Emotional data:', JSON.stringify(emotionalData))
      if (emotionalData.easy_situations.length || emotionalData.hard_situations.length) {
        console.log('[7] Calling api.emotional.create...')
        try {
          await api.emotional.create(emotionalData)
          console.log('[8] Emotional profile created')
        } catch (emoErr) {
          console.error('[7b] ERROR creating emotional:', emoErr)
          throw emoErr
        }
      } else {
        console.log('[7] No emotional data to save')
      }
      console.log('[8a] Emotional section done - about to save preferences')

      // Update preferences
      console.log('[9] Calling api.preferences.update...')
      try {
        await api.preferences.update({
          min_age: 18,
          max_age: 99,
          genders_of_interest: ['everyone'],
        })
        console.log('[10] Preferences updated')
      } catch (prefErr) {
        console.error('[9b] ERROR updating preferences:', prefErr)
        throw prefErr
      }
      console.log('[10a] Preferences section done - about to trigger matching')

      // Trigger background matching worker
      console.log('[11] Triggering matching worker...')
      window.showToast('Finding your people...')
      try {
        await api.emotional.triggerMatching()
        console.log('[12] Matching worker triggered successfully')
      } catch (matchErr) {
        console.warn('[12b] Matching worker trigger failed (non-fatal):', matchErr)
        // Non-fatal - worker may not be running in dev
      }

      console.log('[13] Showing toast and navigating...')
      window.showToast('Profile saved! Finding your matches...')
      console.log('[14] Calling setScreen(swipe)...')
      setScreen('swipe')
      console.log('[15] setScreen called - saveOnboarding complete')
    } catch (err) {
      console.error('=== Onboarding save error ===', err)
      console.error('Error stack:', err.stack)
      setError(err.message || String(err))
    } finally {
      console.log('[16] Setting saving to false')
      setSaving(false)
    }
    console.log('=== saveOnboarding END (after finally) ===')
  }

  const stepTitles = ['About You', 'Photos', 'Your Tastes', 'What Helps You']
  const stepSubtitles = [
    'Help others get to know you. You can update this later.',
    'Add at least one photo. Profiles with photos get 3x more matches.',
    'Add things you love. For each, pick how much it matters — this shapes your matches.',
    'Optional — these answers are <strong>private</strong> and <strong>never shown to anyone</strong>. They only improve match quality.',
  ]

  const getStepContent = (stepIndex) => {
    const stepId = steps[stepIndex]
    switch (stepId) {
      case 'about':
        return (
          <div class="onboarding-step" data-step="0" id="stepAbout">
            <h2 class="onboarding-title">{stepTitles[0]}</h2>
            <p class="onboarding-subtitle">{stepSubtitles[0]}</p>
            <form id="aboutForm">
              <div class="input-group">
                <label class="input-label" for="firstName">First Name</label>
                <input
                  type="text"
                  id="firstName"
                  name="first_name"
                  class="input-field"
                  value={formData.about.first_name}
                  maxLength="50"
                  required
                  autoComplete="given-name"
                  onChange={e => updateFormData('about', { first_name: e.target.value })}
                />
              </div>
              <div class="input-group">
                <label class="input-label" for="bio">Short Bio</label>
                <textarea
                  id="bio"
                  name="bio"
                  class="input-field textarea-auto-grow"
                  placeholder="A few words about yourself..."
                  maxLength="300"
                  autoComplete="off"
                  value={formData.about.bio}
                  onChange={e => updateFormData('about', { bio: e.target.value })}
                  style={{ minHeight: '100px', resize: 'none', overflow: 'hidden' }}></textarea>
                <p class="input-hint"><span id="bioCount">{formData.about.bio.length}</span>/300 characters</p>
              </div>
            </form>
          </div>
        )
      case 'photos':
        return (
          <div class="onboarding-step" data-step="1" id="stepPhotos">
            <h2 class="onboarding-title">{stepTitles[1]}</h2>
            <p class="onboarding-subtitle">{stepSubtitles[1]}</p>
            <div class="photo-grid" id="photoGrid">
              {formData.photos.map((photo, i) => (
                <div class="photo-slot" key={i}>
                  <img src={photo} alt="Profile photo" />
                  <button type="button" class="photo-remove" aria-label="Remove photo" onClick={() => removePhoto(i)}>
                    <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth={2.5}><line x1="18" y1="6" x2="6" y2="18"></line><line x1="6" y1="6" x2="18" y2="18"></line></svg>
                  </button>
                </div>
              ))}
              <button type="button" class="photo-slot add-photo" id="addPhotoBtn" aria-label="Add photo" onClick={() => fileInputRef.current?.click()}>
                <svg width="32" height="32" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth={2} strokeLinecap="round" strokeLinejoin="round"><line x1="12" y1="5" x2="12" y2="19"></line><line x1="5" y1="12" x2="19" y2="12"></line></svg>
                <span>Add Photo</span>
              </button>
              <input type="file" ref={fileInputRef} id="photoInput" accept="image/*" capture="environment" style={{ display: 'none' }} multiple onChange={handlePhotoUpload} />
            </div>
          </div>
        )
      case 'tastes':
        return (
          <div class="onboarding-step" data-step="2" id="stepTastes">
            <h2 class="onboarding-title">{stepTitles[2]}</h2>
            <p class="onboarding-subtitle">{stepSubtitles[2]}</p>
            <div id="tasteCategories">
              {TASTE_CATEGORIES.map(cat => (
                <div class="taste-category" key={cat.key} data-category={cat.key}>
                  <div class="taste-category-header">
                    <span class="taste-category-title">{cat.label}</span>
                    <span class="taste-category-hint">{cat.hint}</span>
                  </div>
                  <div class="taste-tags" id={`tags-${cat.key}`} data-category={cat.key} role="list" aria-label={`${cat.label} items`}>
                    {(formData.tastes[cat.key] || []).map((item, idx) => (
                      <span class="taste-tag selected" key={idx} data-name={item.name} data-weight={item.weight} role="listitem">
                        {item.name}
                        <span class="taste-tag-remove" data-category={cat.key} data-name={item.name} aria-label={`Remove ${item.name}`} onClick={() => removeTasteTag(cat.key, item.name)}>
                          <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth={2.5}><line x1="18" y1="6" x2="6" y2="18"></line><line x1="6" y1="6" x2="18" y2="18"></line></svg>
                        </span>
                      </span>
                    ))}
                  </div>
                  <div class="taste-input-row">
                    <div class="taste-input input-group" style={{ marginBottom: 0, flex: 1 }}>
                      <input
                        type="text"
                        class="taste-input-field input-field"
                        placeholder={`Add ${cat.label.toLowerCase()}...`}
                        data-category={cat.key}
                        aria-label={`Add ${cat.label.toLowerCase()}`}
                        value={tasteInputs[cat.key] || ''}
                        onChange={e => setTasteInputs(prev => ({ ...prev, [cat.key]: e.target.value }))}
                        onKeyDown={e => {
                      console.log('[Onboarding] onKeyDown:', { key: e.key, value: e.target.value, tasteInputs: tasteInputs[cat.key], tasteWeights: tasteWeights[cat.key] })
                      if (e.key === 'Enter' && e.target.value.trim()) {
                        addTasteTag(cat.key, e.target.value.trim(), tasteWeights[cat.key] || 3)
                      }
                    }}
                      />
                    </div>
                    <select class="weight-select input-field" style={{ marginBottom: 0 }} data-category={cat.key} aria-label="How much this matters" value={tasteWeights[cat.key] || 3} onChange={e => setTasteWeights(prev => ({ ...prev, [cat.key]: parseInt(e.target.value) }))}>
                      {WEIGHT_OPTIONS.map(w => <option key={w.value} value={w.value}>{w.label}</option>)}
                    </select>
                  </div>
                </div>
              ))}
            </div>
          </div>
        )
      case 'emotional':
        return (
          <div class="onboarding-step" data-step="3" id="stepEmotional">
            <h2 class="onboarding-title">{stepTitles[3]}</h2>
            <p class="onboarding-subtitle">{stepSubtitles[3]}</p>

            <div class="privacy-note" role="note">
              <svg class="privacy-note-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth={2}><path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"></path></svg>
              <div class="privacy-note-text">Your answers here are <strong>only used for compatibility simulation</strong>. No other user will ever see them — not your matches, not anyone. You can skip any question.</div>
            </div>

            <div class="emotional-question">
              <label class="emotional-question-label">Things I find easy / energizing</label>
              <p class="emotional-question-hint">Situations where you feel comfortable, confident, or recharged. Examples: "Deep 1-on-1 conversations", "Planning trips with friends", "Learning something new alone", "Hosting dinner parties".</p>
              <div class="taste-tags" id="easyTags" role="list" aria-label="Easy situations">
                {formData.emotional.easy_situations.map(s => (
                  <span class="taste-tag selected" key={s} data-name={s} role="listitem">{s}<span class="taste-tag-remove" data-type="easy" data-name={s} aria-label={`Remove ${s}`} onClick={() => removeEasyTag(s)}><svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth={2.5}><line x1="18" y1="6" x2="6" y2="18"></line><line x1="6" y1="6" x2="18" y2="18"></line></svg></span></span>
                ))}
              </div>
              <div class="taste-input-row">
                <div class="taste-input input-group" style={{ marginBottom: 0, flex: 1 }}>
                  <input
                    type="text"
                    class="taste-input-field input-field"
                    id="easyInput"
                    placeholder="Add an easy situation..."
                    aria-label="Add an easy situation"
                    value={easyInput}
                    onChange={e => setEasyInput(e.target.value)}
                    onKeyDown={e => e.key === 'Enter' && e.target.value.trim() && addEasyTag(e.target.value.trim())}
                  />
                </div>
              </div>
            </div>

            <div class="emotional-question">
              <label class="emotional-question-label">Things I find hard / draining</label>
              <p class="emotional-question-hint">Situations that stress you out or take energy. For each, say how hard (1–5) and what helps. Examples: "Large parties — 4 — Having a quiet corner to recharge", "Conflict with partner — 5 — Taking 20 min space then checking in gently".</p>
              <div id="hardSituations">
                {hardSituations.map((hs, idx) => (
                  <div class="hard-situation" key={idx} data-index={idx}>
                    <div class="hard-situation-header">
                      <input
                        type="text"
                        class="hard-situation-input input-field"
                        style={{ marginBottom: 0, flex: 1 }}
                        placeholder="Situation (e.g., Large parties)"
                        aria-label="Hard situation"
                        value={hs.situation}
                        onChange={e => updateHardSituation(idx, 'situation', e.target.value)}
                      />
                      <button type="button" class="hard-situation-remove" data-index={idx} aria-label="Remove this situation" onClick={() => removeHardSituation(idx)}>
                        <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth={2.5}><line x1="18" y1="6" x2="6" y2="18"></line><line x1="6" y1="6" x2="18" y2="18"></line></svg>
                      </button>
                    </div>
                    <div class="hard-situation-row">
                      <div class="taste-input input-group" style={{ marginBottom: 0, flex: 1 }}>
                        <input
                          type="number"
                          class="hard-trait-input input-field"
                          min="1"
                          max="5"
                          value={hs.trait_rating}
                          placeholder="How hard (1–5)"
                          aria-label="How hard (1-5)"
                          onChange={e => updateHardSituation(idx, 'trait_rating', parseInt(e.target.value) || 3)}
                        />
                      </div>
                      <div class="taste-input input-group" style={{ marginBottom: 0, flex: 2 }}>
                        <input
                          type="text"
                          class="hard-helps-input input-field"
                          placeholder="What helps (e.g., Having a quiet corner)"
                          aria-label="What helps"
                          value={hs.what_helps}
                          onChange={e => updateHardSituation(idx, 'what_helps', e.target.value)}
                        />
                      </div>
                    </div>
                  </div>
                ))}
              </div>
              <button type="button" class="btn btn-secondary" id="addHardBtn" style={{ width: 'auto', marginTop: 'var(--space-3)' }} onClick={addHardSituation}>+ Add another</button>
            </div>
          </div>
        )
    }
  }

  return (
    <div class="screen active" id="onboardingScreen">
      <div class="onboarding-page">
        <div class="onboarding-header">
          <div style={{ textAlign: 'center' }}>
            <Logo size={48} />
          </div>
          <div class="onboarding-progress" role="progressbar" aria-valuenow={currentStep + 1} aria-valuemin="1" aria-valuemax={steps.length} aria-label="Onboarding progress">
            {steps.map((_, i) => (
              <div key={i} class="onboarding-progress-step" data-step={i}>
                {i < currentStep && <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth={3} strokeLinecap="round" strokeLinejoin="round"><polyline points="20 6 9 17 4 12"></polyline></svg>}
              </div>
            ))}
          </div>
        </div>

        <div class="onboarding-scroll-area" id="onboardingScrollArea">
          <div class="onboarding-step-content" style={{
            opacity: isTransitioning ? 0 : 1,
            transform: isTransitioning
              ? (transitionDirection === 'forward' ? 'translateX(-20px)' : 'translateX(20px)')
              : 'translateX(0)',
            transition: 'opacity 150ms ease-out, transform 150ms ease-out',
          }}>
            {getStepContent(currentStep)}
          </div>
        </div>

        <div class="onboarding-footer">
          <button type="button" class="btn btn-secondary" id="btnBack" style={{ flex: 1 }} onClick={handleBack} disabled={currentStep === 0 || isTransitioning || saving}>Back</button>
          <button type="button" class="btn btn-primary" id="btnNext" style={{ flex: 1 }} onClick={handleNext} disabled={isTransitioning || saving}>
            {saving ? 'Saving...' : currentStep === steps.length - 1 ? 'Finish' : 'Next'}
          </button>
        </div>
        {error && <p class="input-error" style={{ marginTop: '12px' }}>{error}</p>}
      </div>
    </div>
  )
}