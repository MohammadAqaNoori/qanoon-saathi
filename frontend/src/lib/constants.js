export const CATEGORY_LABELS = {
  constitutional: 'Constitution',
  criminal: 'Criminal',
  civil: 'Civil',
  family: 'Family',
  property: 'Property',
  labour: 'Labour',
  cyber: 'Cyber crime',
  consumer: 'Consumer',
  commercial: 'Commercial',
  evidence: 'Evidence',
  tax: 'Tax',
  corporate: 'Companies',
  immigration: 'Identity and travel',
  intellectual: 'Intellectual property',
}
export const categoryLabel = (c) => CATEGORY_LABELS[c] || c

export const PRACTICE_AREAS = ['criminal', 'family', 'property', 'labour', 'cyber', 'consumer', 'commercial', 'civil', 'tax', 'corporate', 'immigration', 'constitutional']
export const LANGUAGES = ['Urdu', 'English', 'Punjabi', 'Sindhi', 'Pashto', 'Balochi']
export const COURTS = ['Supreme Court', 'Federal Shariat Court', 'Lahore High Court', 'Sindh High Court', 'Peshawar High Court', 'Balochistan High Court', 'Islamabad High Court', 'Other']
