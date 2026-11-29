import { h } from 'preact'
import { useState, useEffect, useRef } from 'preact/hooks'
import { setScreen, markScreenReady, user } from '../app.jsx'
import { api } from '../api.js'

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
  const steps = ['about', 'photos', 'tastes', 'emotional']
  const [formData, setFormData] = useState({
    about: { first_name: user.value?.first_name || '', bio: '' },
    photos: [],
    tastes: {},
    emotional: { easy_situations: [], hard_situations: [] },
  })
  const [tasteInputs, setTasteInputs] = useState({})
  const [easyInput, setEasyInput] = useState('')
  const [hardSituations, setHardSituations] = useState([{ situation: '', trait_rating: 3, what_helps: '' }])
  const fileInputRef = useRef(null)

  useEffect(() => {
    markScreenReady()
    // Load existing profile data
    loadProfile()
  }, [])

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
      setCurrentStep(currentStep + 1)
      setError('')
    } else {
      await saveOnboarding()
    }
  }

  const handleBack = () => {
    if (currentStep > 0) setCurrentStep(currentStep - 1)
  }

  const addTasteTag = (category, name, weight) => {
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
      // Update profile (about)
      await api.profile.create({
        first_name: formData.about.first_name.trim(),
        bio: formData.about.bio.trim(),
      })

      // Save tastes
      for (const [category, items] of Object.entries(formData.tastes)) {
        await api.profile.update({
          [category]: {
            items: items.map(i => i.name),
            weights: Object.fromEntries(items.map(i => [i.name, i.weight])),
          }
        })
      }

      // Save emotional
      const emotionalData = {
        easy_situations: formData.emotional.easy_situations,
        hard_situations: hardSituations.filter(h => h.situation.trim()).map(h => ({
          situation: h.situation.trim(),
          trait_rating: h.trait_rating,
          what_helps: h.what_helps.trim(),
        })),
      }
      if (emotionalData.easy_situations.length || emotionalData.hard_situations.length) {
        await api.emotional.create(emotionalData)
      }

      // Update preferences
      await api.preferences.update({
        min_age: 18,
        max_age: 99,
        genders_of_interest: ['everyone'],
      })

      window.showToast('Profile saved! Finding your matches...')
      setScreen('swipe')
    } catch (err) {
      setError(err.message)
    } finally {
      setSaving(false)
    }
  }

  const renderStep = () => {
    const stepId = steps[currentStep]
    switch (stepId) {
      case 'about':
        return (
          <div class="onboarding-step active" data-step="0" id="stepAbout">
            <h2 class="onboarding-title">About You</h2>
            <p class="onboarding-subtitle">Help others get to know you. You can update this later.</p>
            <form id="aboutForm">
              <div class="input-group">
                <label class="input-label" for="firstName">First Name</label>
                <input type="text" id="firstName" name="first_name" value={formData.about.first_name} maxLength="50" required autoComplete="given-name" onChange={e => updateFormData('about', { first_name: e.target.value })} />
              </div>
              <div class="input-group">
                <label class="input-label" for="bio">Short Bio</label>
                <textarea id="bio" name="bio" rows="4" placeholder="A few words about yourself..." maxLength="300" autoComplete="off" value={formData.about.bio} onChange={e => updateFormData('about', { bio: e.target.value })}></textarea>
                <p class="input-hint"><span id="bioCount">{formData.about.bio.length}</span>/300 characters</p>
              </div>
            </form>
          </div>
        )
      case 'photos':
        return (
          <div class="onboarding-step active" data-step="1" id="stepPhotos">
            <h2 class="onboarding-title">Photos</h2>
            <p class="onboarding-subtitle">Add at least one photo. Profiles with photos get 3x more matches.</p>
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
          <div class="onboarding-step active" data-step="2" id="stepTastes">
            <h2 class="onboarding-title">Your Tastes</h2>
            <p class="onboarding-subtitle">Add things you love. For each, pick how much it matters — this shapes your matches.</p>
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
                      <input type="text" class="taste-input-field" placeholder={`Add ${cat.label.toLowerCase()}...`} data-category={cat.key} aria-label={`Add ${cat.label.toLowerCase()}`} value={tasteInputs[cat.key] || ''} onChange={e => setTasteInputs(prev => ({ ...prev, [cat.key]: e.target.value }))} onKeyDown={e => e.key === 'Enter' && e.target.value.trim() && (addTasteTag(cat.key, e.target.value.trim(), document.querySelector(`.weight-select[data-category="${cat.key}"]`)?.value || 3))} />
                    </div>
                    <select class="weight-select input-group" style={{ marginBottom: 0 }} data-category={cat.key} aria-label="How much this matters">
                      {WEIGHT_OPTIONS.map(w => <option key={w.value} value={w.value} defaultSelected={w.value === 3}>{w.label}</option>)}
                    </select>
                  </div>
                </div>
              ))}
            </div>
          </div>
        )
      case 'emotional':
        return (
          <div class="onboarding-step active" data-step="3" id="stepEmotional">
            <h2 class="onboarding-title">What Helps You</h2>
            <p class="onboarding-subtitle">Optional — these answers are <strong>private</strong> and <strong>never shown to anyone</strong>. They only improve match quality.</p>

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
                  <input type="text" class="taste-input-field" id="easyInput" placeholder="Add an easy situation..." aria-label="Add an easy situation" value={easyInput} onChange={e => setEasyInput(e.target.value)} onKeyDown={e => e.key === 'Enter' && e.target.value.trim() && addEasyTag(e.target.value.trim())} />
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
                      <input type="text" class="hard-situation-input input-group" style={{ marginBottom: 0, flex: 1 }} placeholder="Situation (e.g., Large parties)" aria-label="Hard situation" value={hs.situation} onChange={e => updateHardSituation(idx, 'situation', e.target.value)} />
                      <button type="button" class="hard-situation-remove" data-index={idx} aria-label="Remove this situation" onClick={() => removeHardSituation(idx)}><svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth={2.5}><line x1="18" y1="6" x2="6" y2="18"></line><line x1="6" y1="6" x2="18" y2="18"></line></svg></button>
                    </div>
                    <div class="hard-situation-row">
                      <div class="taste-input input-group" style={{ marginBottom: 0, flex: 1 }}>
                        <input type="number" class="hard-trait-input" min="1" max="5" value={hs.trait_rating} placeholder="How hard (1–5)" aria-label="How hard (1-5)" onChange={e => updateHardSituation(idx, 'trait_rating', parseInt(e.target.value) || 3)} />
                      </div>
                      <div class="taste-input input-group" style={{ marginBottom: 0, flex: 2 }}>
                        <input type="text" class="hard-helps-input" placeholder="What helps (e.g., Having a quiet corner)" aria-label="What helps" value={hs.what_helps} onChange={e => updateHardSituation(idx, 'what_helps', e.target.value)} />
                      </div>
                    </div>
                  </div>
                ))}
              </div>
              <button type="button" class="btn btn-secondary" id="addHardBtn" style={{ width: 'auto' }} onClick={addHardSituation}>+ Add another</button>
            </div>
          </div>
        )
    }
  }

  return (
    <div class="screen active" id="onboardingScreen">
      <div class="page">
        <div class="onboarding-progress" role="progressbar" aria-valuenow={currentStep + 1} aria-valuemin="1" aria-valuemax={steps.length} aria-label="Onboarding progress">
          {steps.map((_, i) => (
            <div key={i} class="onboarding-progress-step" data-step={i}>
              {i < currentStep && <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth={3} strokeLinecap="round" strokeLinejoin="round"><polyline points="20 6 9 17 4 12"></polyline></svg>}
            </div>
          ))}
        </div>

        {renderStep()}

        <div style={{ display: 'flex', gap: '12px', marginTop: '24px', paddingTop: '16px', borderTop: '1px solid var(--color-border)' }}>
          <button type="button" class="btn btn-secondary" id="btnBack" style={{ flex: 1 }} onClick={handleBack} disabled={currentStep === 0}>Back</button>
          <button type="button" class="btn btn-primary" id="btnNext" style={{ flex: 1 }} onClick={handleNext} disabled={saving}>
            {saving ? 'Saving...' : currentStep === steps.length - 1 ? 'Finish' : 'Next'}
          </button>
        </div>
        {error && <p class="input-error" style={{ marginTop: '12px' }}>{error}</p>}
      </div>
    </div>
  )
}