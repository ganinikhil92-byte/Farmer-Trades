import React from 'react';

/**
 * Placeholder shown when no seller has provided an image for the produce listing.
 * Neutral, high-contrast, self-contained SVG data URL.
 */
export const NO_PHOTO_UPLOADED_PLACEHOLDER =
  'data:image/svg+xml;utf8,' +
  encodeURIComponent(
    '<svg xmlns="http://www.w3.org/2000/svg" width="400" height="300" viewBox="0 0 400 300">' +
      '<rect width="400" height="300" fill="#f8fafc"/>' +
      '<rect x="8" y="8" width="384" height="284" rx="10" fill="none" stroke="#e2e8f0" stroke-width="2" stroke-dasharray="6 6"/>' +
      '<g transform="translate(176, 100)" stroke="#94a3b8" stroke-width="2.2" fill="none" stroke-linecap="round" stroke-linejoin="round">' +
        '<path d="M23 19a2 2 0 0 1-2 2H3a2 2 0 0 1-2-2V8a2 2 0 0 1 2-2h4l2-3h6l2 3h4a2 2 0 0 1 2 2z"/>' +
        '<circle cx="12" cy="13" r="4"/>' +
      '</g>' +
      '<text x="200" y="168" text-anchor="middle" font-family="system-ui, -apple-system, sans-serif" font-size="13" font-weight="600" fill="#64748b">No photo uploaded</text>' +
      '<text x="200" y="188" text-anchor="middle" font-family="system-ui, -apple-system, sans-serif" font-size="11" fill="#94a3b8">Seller has not provided a photo</text>' +
    '</svg>'
  );

/**
 * Placeholder shown when a known image URL fails to load (e.g. 404, network error, broken link).
 * Neutral, high-contrast, self-contained SVG data URL.
 */
export const PHOTO_UNAVAILABLE_PLACEHOLDER =
  'data:image/svg+xml;utf8,' +
  encodeURIComponent(
    '<svg xmlns="http://www.w3.org/2000/svg" width="400" height="300" viewBox="0 0 400 300">' +
      '<rect width="400" height="300" fill="#fef2f2"/>' +
      '<rect x="8" y="8" width="384" height="284" rx="10" fill="none" stroke="#fecaca" stroke-width="2" stroke-dasharray="6 6"/>' +
      '<g transform="translate(176, 100)" stroke="#ef4444" stroke-width="2.2" fill="none" stroke-linecap="round" stroke-linejoin="round">' +
        '<circle cx="12" cy="12" r="10"/>' +
        '<line x1="12" y1="8" x2="12" y2="12"/>' +
        '<line x1="12" y1="16" x2="12.01" y2="16"/>' +
      '</g>' +
      '<text x="200" y="168" text-anchor="middle" font-family="system-ui, -apple-system, sans-serif" font-size="13" font-weight="600" fill="#991b1b">Photo unavailable</text>' +
      '<text x="200" y="188" text-anchor="middle" font-family="system-ui, -apple-system, sans-serif" font-size="11" fill="#b91c1c">Image could not be loaded</text>' +
    '</svg>'
  );

/**
 * Official verified farm fruit harvest photos uploaded by the user.
 * Strictly used whenever a farmer publishes fruits or fruits are displayed across the buyer site.
 */
export const OFFICIAL_FRUIT_PHOTOS = {
  WATERMELON: '/produce/fruits/watermelon.jpg',
  POMEGRANATE: '/produce/fruits/pomegranate.jpg',
  PAPAYA: '/produce/fruits/papaya.jpg',
  GRAPES: '/produce/fruits/grapes.jpg',
  BANANA: '/produce/fruits/banana.jpg',
  JACKFRUIT: '/produce/fruits/jackfruit.jpg',
  GUAVA: '/produce/fruits/guava.jpg',
  MANGO: '/produce/mango.jpg',
  SAPOTA: '/produce/sapota.jpg',
} as const;

/**
 * Matches any fruit crop or category to the exact official photo.
 * Ensures that fruits strictly use only these 5 authentic photos.
 */
export function matchOfficialFruitPhoto(name?: string, category?: string): string | null {
  if (!name && !category) return null;
  const n = (name || '').toLowerCase().trim();
  const c = (category || '').toLowerCase().trim();

  // 1. Watermelon (ಕಲ್ಲಂಗಡಿ)
  if (
    n.includes('watermelon') ||
    n.includes('kallangadi') ||
    n.includes('ಕಲ್ಲಂಗಡಿ') ||
    n.includes('sugar baby') ||
    n.includes('namdhari black') ||
    n.includes('kiran')
  ) {
    return OFFICIAL_FRUIT_PHOTOS.WATERMELON;
  }

  // 2. Pomegranate (ದಾಳಿಂಬೆ)
  if (
    n.includes('pomegranate') ||
    n.includes('dalimbe') ||
    n.includes('dalimb') ||
    n.includes('ದಾಳಿಂಬೆ') ||
    n.includes('bhagwa') ||
    n.includes('arakta') ||
    n.includes('ganesh') ||
    n.includes('ruby')
  ) {
    return OFFICIAL_FRUIT_PHOTOS.POMEGRANATE;
  }

  // 3. Papaya (ಪರಂಗಿ ಹಣ್ಣು)
  if (
    n.includes('papaya') ||
    n.includes('parangi') ||
    n.includes('ಪರಂಗಿ') ||
    n.includes('red lady') ||
    n.includes('taiwan hybrid') ||
    n.includes('coorg honey')
  ) {
    return OFFICIAL_FRUIT_PHOTOS.PAPAYA;
  }

  // 4. Grapes (ದ್ರಾಕ್ಷಿ)
  if (
    n.includes('grape') ||
    n.includes('grapes') ||
    n.includes('drakshi') ||
    n.includes('ದ್ರಾಕ್ಷಿ') ||
    n.includes('bangalore blue') ||
    n.includes('thompson seedless') ||
    n.includes('dilkush') ||
    n.includes('sharad')
  ) {
    return OFFICIAL_FRUIT_PHOTOS.GRAPES;
  }

  // 5. Banana (ಬಾಳೆಹಣ್ಣು)
  if (
    n.includes('banana') ||
    n.includes('bale') ||
    n.includes('ಬಾಳೆ') ||
    n.includes('grand naine') ||
    n.includes('robusta') ||
    n.includes('elakki') ||
    n.includes('yellaki') ||
    n.includes('nendran')
  ) {
    return OFFICIAL_FRUIT_PHOTOS.BANANA;
  }

  // 6. Jackfruit (ಹಲಸು)
  if (
    n.includes('jackfruit') ||
    n.includes('halasu') ||
    n.includes('ಹಲಸು') ||
    n.includes('katahal') ||
    n.includes('kathal') ||
    n.includes('chandra halasu') ||
    n.includes('rudrakshi')
  ) {
    return OFFICIAL_FRUIT_PHOTOS.JACKFRUIT;
  }

  // 7. Guava (ಸೀಬೆಹಣ್ಣು)
  if (
    n.includes('guava') ||
    n.includes('seebe') ||
    n.includes('ಸೀಬೆ') ||
    n.includes('amrood') ||
    n.includes('allahabad safeda') ||
    n.includes('lucknow 49') ||
    n.includes('arka kiran') ||
    n.includes('taiwan pink')
  ) {
    return OFFICIAL_FRUIT_PHOTOS.GUAVA;
  }

  // 8. Mango (ಮಾವಿನ ಹಣ್ಣು)
  if (
    n.includes('mango') ||
    n.includes('mavu') ||
    n.includes('mavina') ||
    n.includes('ಮಾವಿನ') ||
    n.includes('ಮಾವು') ||
    n.includes('alphonso') ||
    n.includes('badami') ||
    n.includes('totapuri') ||
    n.includes('raspuri') ||
    n.includes('mallika') ||
    n.includes('kesar') ||
    n.includes('dasheri')
  ) {
    return OFFICIAL_FRUIT_PHOTOS.MANGO;
  }

  // 9. Sapota / Chikoo (ಸಪೋಟ / ಚಿಕ್ಕು)
  if (
    n.includes('sapota') ||
    n.includes('chikoo') ||
    n.includes('chiku') ||
    n.includes('ಸಪೋಟ') ||
    n.includes('ಚಿಕ್ಕು') ||
    n.includes('kalipatti') ||
    n.includes('cricket ball')
  ) {
    return OFFICIAL_FRUIT_PHOTOS.SAPOTA;
  }

  // If designated under Fruit category or general fruit keyword:
  if (
    c === 'fruits' ||
    c === 'fruit' ||
    n.includes('fruit') ||
    n.includes('apple') ||
    n.includes('orange') ||
    n.includes('lemon') ||
    n.includes('citrus')
  ) {
    if (n.includes('apple') || n.includes('lemon') || n.includes('orange') || n.includes('citrus')) {
      return OFFICIAL_FRUIT_PHOTOS.WATERMELON;
    }
    return OFFICIAL_FRUIT_PHOTOS.BANANA;
  }

  return null;
}

/**
 * Official verified farm vegetable harvest photos uploaded by the user.
 * Strictly used whenever a farmer publishes vegetables or vegetables are displayed.
 * "only use these vegetables whenever a farmer is listing a vegetable , remember do not use any other image"
 */
export const OFFICIAL_VEGETABLE_PHOTOS = {
  CARROT: '/produce/vegetables/carrot.jpg',
  BRINJAL: '/produce/vegetables/brinjal.jpg',
  POTATO: '/produce/vegetables/potato.jpg',
  CAULIFLOWER: '/produce/vegetables/cauliflower.jpg',
  BEANS: '/produce/vegetables/beans.jpg',
  CUCUMBER: '/produce/vegetables/cucumber.jpg',
  CABBAGE: '/produce/vegetables/cabbage.jpg',
  TOMATO: '/produce/vegetables/tomato.jpg',
  CAPSICUM: '/produce/vegetables/capsicum.jpg',
  LADIES_FINGER: '/produce/vegetables/bhendi.jpg',
  ONION: '/produce/vegetables/onion.jpg',
  GREEN_CHILLI: '/produce/vegetables/green_chilli.jpg',
} as const;

/**
 * Matches any vegetable crop or category to the exact official photo.
 * Ensures that vegetables strictly use only these 12 authentic photos.
 */
export function matchOfficialVegetablePhoto(name?: string, category?: string): string | null {
  if (!name && !category) return null;
  const n = (name || '').toLowerCase().trim();
  const c = (category || '').toLowerCase().trim();

  // 1. Carrot (ಕ್ಯಾರೆಟ್)
  if (n.includes('carrot') || n.includes('kyaret') || n.includes('ಕ್ಯಾರೆಟ್') || n.includes('gajar')) {
    return OFFICIAL_VEGETABLE_PHOTOS.CARROT;
  }

  // 2. Brinjal / Eggplant (ಬದನೆಕಾಯಿ)
  if (
    n.includes('brinjal') ||
    n.includes('eggplant') ||
    n.includes('aubergine') ||
    n.includes('badanekayi') ||
    n.includes('badane') ||
    n.includes('ಬದನೆ') ||
    n.includes('mattu gulla') ||
    n.includes('baingan')
  ) {
    return OFFICIAL_VEGETABLE_PHOTOS.BRINJAL;
  }

  // 3. Potato (ಆಲೂಗಡ್ಡೆ)
  if (
    n.includes('potato') ||
    n.includes('aloo') ||
    n.includes('alu') ||
    n.includes('ಆಲೂಗಡ್ಡೆ') ||
    n.includes('kufri')
  ) {
    return OFFICIAL_VEGETABLE_PHOTOS.POTATO;
  }

  // 4. Cauliflower (ಹೂಕೋಸು)
  if (
    n.includes('cauliflower') ||
    n.includes('hukosu') ||
    n.includes('hookosu') ||
    n.includes('ಹೂಕೋಸು') ||
    n.includes('gobhi') ||
    n.includes('phool gobhi')
  ) {
    return OFFICIAL_VEGETABLE_PHOTOS.CAULIFLOWER;
  }

  // 5. Beans (ಹುರುಳಿಕಾಯಿ / ಬೀನ್ಸ್)
  if (
    n.includes('bean') ||
    n.includes('beans') ||
    n.includes('hurulikayi') ||
    n.includes('ಹುರುಳಿಕಾಯಿ') ||
    n.includes('ಬೀನ್ಸ್') ||
    n.includes('french bean') ||
    n.includes('cluster bean')
  ) {
    return OFFICIAL_VEGETABLE_PHOTOS.BEANS;
  }

  // 6. Cucumber (ಸೌತೆಕಾಯಿ)
  if (
    n.includes('cucumber') ||
    n.includes('sauthe') ||
    n.includes('southe') ||
    n.includes('ಸೌತೆಕಾಯಿ') ||
    n.includes('kheera') ||
    n.includes('kakdi')
  ) {
    return OFFICIAL_VEGETABLE_PHOTOS.CUCUMBER;
  }

  // 7. Cabbage (ಎಲೆಕೋಸು)
  if (
    n.includes('cabbage') ||
    n.includes('elekosu') ||
    n.includes('ಎಲೆಕೋಸು') ||
    n.includes('patta gobhi') ||
    n.includes('bandh gobhi')
  ) {
    return OFFICIAL_VEGETABLE_PHOTOS.CABBAGE;
  }

  // 8. Tomato (ಟೊಮೆಟೊ / ಟೊಮ್ಯಾಟೊ)
  if (
    n.includes('tomato') ||
    n.includes('tomoto') ||
    n.includes('ಟೊಮೆಟೊ') ||
    n.includes('ಟೊಮ್ಯಾಟೊ') ||
    n.includes('tamatar') ||
    n.includes('kashi vishesh') ||
    n.includes('arka rakshak') ||
    n.includes('arka saurabh')
  ) {
    return OFFICIAL_VEGETABLE_PHOTOS.TOMATO;
  }

  // 9. Capsicum / Bell Pepper (ದಪ್ಪ ಮೆಣಸಿನಕಾಯಿ)
  if (
    n.includes('capsicum') ||
    n.includes('bell pepper') ||
    n.includes('dappa menasina') ||
    n.includes('ದಪ್ಪ ಮೆಣಸಿನಕಾಯಿ') ||
    n.includes('shimla mirch')
  ) {
    return OFFICIAL_VEGETABLE_PHOTOS.CAPSICUM;
  }

  // 10. Ladies Finger / Bhendi / Okra (ಬೆಂಡೆಕಾಯಿ)
  if (
    n.includes('ladies finger') ||
    n.includes('lady finger') ||
    n.includes('bhendi') ||
    n.includes('bhindi') ||
    n.includes('okra') ||
    n.includes('bendekayi') ||
    n.includes('ಬೆಂಡೆಕಾಯಿ') ||
    n.includes('arka anamika')
  ) {
    return OFFICIAL_VEGETABLE_PHOTOS.LADIES_FINGER;
  }

  // 11. Onion (ಈರುಳ್ಳಿ)
  if (
    n.includes('onion') ||
    n.includes('eerulli') ||
    n.includes('irulli') ||
    n.includes('ಈರುಳ್ಳಿ') ||
    n.includes('pyaz') ||
    n.includes('bellary red') ||
    n.includes('bangalore rose')
  ) {
    return OFFICIAL_VEGETABLE_PHOTOS.ONION;
  }

  // 12. Green Chilli / Chilli (ಹಸಿಮೆಣಸಿನಕಾಯಿ) — exclude dry/red chilli & spices
  if (
    c !== 'spices' &&
    !n.includes('dry chilli') &&
    !n.includes('red chilli') &&
    !n.includes('byadgi') &&
    !n.includes('byadagi') &&
    !n.includes('guntur') &&
    !n.includes('ಒಣ ಮೆಣಸಿನಕಾಯಿ') &&
    (n.includes('chilli') ||
      n.includes('chili') ||
      n.includes('mirchi') ||
      n.includes('menasina') ||
      n.includes('menasu') ||
      n.includes('ಮೆಣಸಿನಕಾಯಿ') ||
      n.includes('green pepper'))
  ) {
    return OFFICIAL_VEGETABLE_PHOTOS.GREEN_CHILLI;
  }

  // If designated under Vegetable category or general vegetable keyword:
  // Strictly enforce only these verified vegetable images as requested:
  if (
    c === 'vegetable' ||
    c === 'vegetables' ||
    c === 'vegetable_crops' ||
    c === 'veg' ||
    n.includes('vegetable')
  ) {
    const allVegPhotos = [
      OFFICIAL_VEGETABLE_PHOTOS.TOMATO,
      OFFICIAL_VEGETABLE_PHOTOS.POTATO,
      OFFICIAL_VEGETABLE_PHOTOS.ONION,
      OFFICIAL_VEGETABLE_PHOTOS.CARROT,
      OFFICIAL_VEGETABLE_PHOTOS.BRINJAL,
      OFFICIAL_VEGETABLE_PHOTOS.CABBAGE,
      OFFICIAL_VEGETABLE_PHOTOS.CAULIFLOWER,
      OFFICIAL_VEGETABLE_PHOTOS.BEANS,
      OFFICIAL_VEGETABLE_PHOTOS.CUCUMBER,
      OFFICIAL_VEGETABLE_PHOTOS.CAPSICUM,
      OFFICIAL_VEGETABLE_PHOTOS.LADIES_FINGER,
      OFFICIAL_VEGETABLE_PHOTOS.GREEN_CHILLI,
    ];
    let hash = 0;
    for (let i = 0; i < n.length; i++) {
      hash = (hash << 5) - hash + n.charCodeAt(i);
      hash |= 0;
    }
    const idx = Math.abs(hash) % allVegPhotos.length;
    return allVegPhotos[idx];
  }

  return null;
}

/**
 * Official verified farm millet harvest photos uploaded by the user.
 */
export const OFFICIAL_MILLET_PHOTOS = {
  PADDY_RICE: '/produce/paddy.jpg',
  FINGER_MILLET_RAGI: '/produce/ragi.jpg',
  SORGHUM_JOWAR: '/produce/jowar.jpg',
  MAIZE: '/produce/maize.jpg',
  WHEAT: '/produce/wheat.jpg',
  PEARL_MILLET_BAJRA: '/produce/millets/pearl_millet_bajra.jpg',
  FOXTAIL_MILLET: '/produce/millets/foxtail_millet.jpg',
  LITTLE_MILLET: '/produce/millets/little_millet.jpg',
  PROSO_MILLET: '/produce/millets/proso_millet.jpg',
  BARNYARD_MILLET: '/produce/millets/barnyard_millet.jpg',
  KODO_MILLET: '/produce/millets/kodo_millet.jpg',
  BROWNTOP_MILLET: '/produce/millets/browntop_millet.jpg',
} as const;

/**
 * Matches all 12 cereals & millets to their exact official photo.
 */
export function matchOfficialMilletPhoto(name?: string, _category?: string): string | null {
  if (!name) return null;
  const n = name.toLowerCase().trim();

  // 0a. Paddy / Rice (ಭತ್ತ)
  if (
    n.includes('paddy') ||
    /\brice\b/.test(n) ||
    n.includes('bhatta') ||
    n.includes('ಭತ್ತ') ||
    n.includes('sona masoori') ||
    n.includes('gangavathi sona')
  ) {
    return OFFICIAL_MILLET_PHOTOS.PADDY_RICE;
  }

  // 0b. Finger Millet / Ragi (ರಾಗಿ)
  if (
    n.includes('ragi') ||
    n.includes('finger millet') ||
    n.includes('ರಾಗಿ') ||
    n.includes('gpu-28') ||
    n.includes('ml-365') ||
    n.includes('indaf')
  ) {
    return OFFICIAL_MILLET_PHOTOS.FINGER_MILLET_RAGI;
  }

  // 0c. Sorghum / Jowar (ಜೋಳ)
  if (
    n.includes('jowar') ||
    n.includes('sorghum') ||
    n.includes('jola') ||
    n.includes('ಜೋಳ') ||
    n.includes('csv-4') ||
    n.includes('csh-')
  ) {
    return OFFICIAL_MILLET_PHOTOS.SORGHUM_JOWAR;
  }

  // 0d. Maize (ಮೆಕ್ಕೆ ಜೋಳ)
  if (
    n.includes('maize') ||
    n.includes('corn') ||
    n.includes('mekke jola') ||
    n.includes('ಮೆಕ್ಕೆ ಜೋಳ') ||
    n.includes('nah-1137') ||
    n.includes('nah-2049')
  ) {
    return OFFICIAL_MILLET_PHOTOS.MAIZE;
  }

  // 0e. Wheat (ಗೋಧಿ)
  if (
    n.includes('wheat') ||
    n.includes('godhi') ||
    n.includes('ಗೋಧಿ') ||
    n.includes('sharbati') ||
    n.includes('dwr-162') ||
    n.includes('dwr-2006')
  ) {
    return OFFICIAL_MILLET_PHOTOS.WHEAT;
  }

  // 1. Pearl Millet / Bajra (ಸಜ್ಜೆ)
  if (
    n.includes('pearl millet') ||
    n.includes('bajra') ||
    n.includes('sajje') ||
    n.includes('ಸಜ್ಜೆ') ||
    n.includes('ictp-8203') ||
    n.includes('ghb-558')
  ) {
    return OFFICIAL_MILLET_PHOTOS.PEARL_MILLET_BAJRA;
  }

  // 2. Foxtail Millet (ನವಣೆ)
  if (
    n.includes('foxtail') ||
    n.includes('navane') ||
    n.includes('ನವಣೆ') ||
    n.includes('kangni') ||
    n.includes('thinai') ||
    n.includes('korra') ||
    n.includes('gpuf-3') ||
    n.includes('sia-326')
  ) {
    return OFFICIAL_MILLET_PHOTOS.FOXTAIL_MILLET;
  }

  // 3. Little Millet (ಸಾಮೆ)
  if (
    n.includes('little millet') ||
    n.includes('saame') ||
    n.includes('same') ||
    n.includes('ಸಾಮೆ') ||
    n.includes('kutki') ||
    n.includes('samai') ||
    n.includes('gpul-6') ||
    n.includes('olm-203')
  ) {
    return OFFICIAL_MILLET_PHOTOS.LITTLE_MILLET;
  }

  // 4. Proso Millet (ಬರಗು)
  if (
    n.includes('proso') ||
    n.includes('baragu') ||
    n.includes('ಬರಗು') ||
    n.includes('chena') ||
    n.includes('panivaragu') ||
    n.includes('gpup-8') ||
    n.includes('gpup-21') ||
    n.includes('gpup-28')
  ) {
    return OFFICIAL_MILLET_PHOTOS.PROSO_MILLET;
  }

  // 5. Barnyard Millet (ಊದಲು)
  if (
    n.includes('barnyard') ||
    n.includes('oodalu') ||
    n.includes('udalu') ||
    n.includes('ಊದಲು') ||
    n.includes('sanwa') ||
    n.includes('jhangora') ||
    n.includes('kuthiraivali') ||
    n.includes('rbk-155') ||
    n.includes('gpuk-3')
  ) {
    return OFFICIAL_MILLET_PHOTOS.BARNYARD_MILLET;
  }

  // 6. Kodo Millet (ಹಾರಕ)
  if (
    n.includes('kodo') ||
    n.includes('haraka') ||
    n.includes('ಹಾರಕ') ||
    n.includes('kodra') ||
    n.includes('varagu') ||
    n.includes('dhb m-93-3')
  ) {
    return OFFICIAL_MILLET_PHOTOS.KODO_MILLET;
  }

  // 7. Browntop Millet (ಕೊರಲೆ)
  if (
    n.includes('browntop') ||
    n.includes('brown top') ||
    n.includes('korale') ||
    n.includes('ಕೊರಲೆ') ||
    n.includes('chhoti kangni') ||
    n.includes('gpubt-2')
  ) {
    return OFFICIAL_MILLET_PHOTOS.BROWNTOP_MILLET;
  }

  return null;
}

/**
 * Official verified farm pulse harvest photos uploaded by the user.
 */
export const OFFICIAL_PULSE_PHOTOS = {
  PIGEON_PEA_TUR: '/produce/pulses/pigeon_pea_tur.jpg',
  BENGAL_GRAM_CHICKPEA: '/produce/pulses/bengal_gram_chickpea.jpg',
  GREEN_GRAM_MOONG: '/produce/pulses/green_gram_moong.jpg',
  BLACK_GRAM_URAD: '/produce/pulses/black_gram_urad.jpg',
  HORSE_GRAM: '/produce/pulses/horse_gram.jpg',
  FIELD_BEAN_AVARE: '/produce/pulses/field_bean_avare.jpg',
  COWPEA: '/produce/pulses/cowpea.jpg',
} as const;

/**
 * Matches verified pulse crops to their exact official photo.
 */
export function matchOfficialPulsePhoto(name?: string, _category?: string): string | null {
  if (!name) return null;
  const n = name.toLowerCase().trim();

  // 1. Pigeon Pea / Red Gram / Tur (ತೊಗರಿ)
  if (
    n.includes('pigeon pea') ||
    n.includes('red gram') ||
    n.includes('togari') ||
    n.includes('ತೊಗರಿ') ||
    n.includes('tur dal') ||
    n.includes('toor') ||
    /\btur\b/.test(n) ||
    n.includes('arhar') ||
    n.includes('brg-') ||
    n.includes('ttb-7') ||
    n.includes('grg-811') ||
    n.includes('ts-3r')
  ) {
    return OFFICIAL_PULSE_PHOTOS.PIGEON_PEA_TUR;
  }

  // 2. Bengal Gram / Chickpea (ಕಡಲೆ)
  if (
    n.includes('bengal gram') ||
    n.includes('chickpea') ||
    n.includes('kadale') ||
    n.includes('ಕಡಲೆ') ||
    n.includes('chana') ||
    n.includes('jg-11') ||
    n.includes('jaki-9218') ||
    n.includes('annigeri-1') ||
    n.includes('bgd-103') ||
    n.includes('kak-2') ||
    n.includes('gbm-2')
  ) {
    return OFFICIAL_PULSE_PHOTOS.BENGAL_GRAM_CHICKPEA;
  }

  // 3. Green Gram / Moong (ಹೆಸರು ಕಾಳು)
  if (
    n.includes('green gram') ||
    n.includes('moong') ||
    n.includes('mung') ||
    n.includes('hesaru') ||
    n.includes('ಹೆಸರು') ||
    n.includes('kkm-3') ||
    n.includes('pusa baisakhi') ||
    n.includes('pdm-84-178') ||
    n.includes('bgs-9')
  ) {
    return OFFICIAL_PULSE_PHOTOS.GREEN_GRAM_MOONG;
  }

  // 4. Black Gram / Urad (ಉದ್ದು)
  if (
    n.includes('black gram') ||
    n.includes('urad') ||
    n.includes('urd') ||
    n.includes('uddu') ||
    n.includes('ಉದ್ದು') ||
    n.includes('lbg-625') ||
    n.includes('lbg-791') ||
    n.includes('karagaon-3') ||
    n.includes('tau-2')
  ) {
    return OFFICIAL_PULSE_PHOTOS.BLACK_GRAM_URAD;
  }

  // 5. Horse Gram (ಹುರುಳಿ)
  if (
    n.includes('horse gram') ||
    n.includes('horsegram') ||
    n.includes('huruli') ||
    n.includes('ಹುರುಳಿ') ||
    n.includes('kulthi') ||
    n.includes('phg-9') ||
    n.includes('gpm-6') ||
    n.includes('crhg-19')
  ) {
    return OFFICIAL_PULSE_PHOTOS.HORSE_GRAM;
  }

  // 6. Field Bean / Avare (ಅವರೆ)
  if (
    n.includes('field bean') ||
    n.includes('avare') ||
    n.includes('ಅವರೆ') ||
    n.includes('hebbal avare') ||
    n.includes('ha-4') ||
    n.includes('dolichos')
  ) {
    return OFFICIAL_PULSE_PHOTOS.FIELD_BEAN_AVARE;
  }

  // 7. Cowpea (ಅಲಸಂದೆ)
  if (
    n.includes('cowpea') ||
    n.includes('alasande') ||
    n.includes('ಅಲಸಂದೆ') ||
    n.includes('lobia') ||
    n.includes('black-eyed pea') ||
    n.includes('kbc-1') ||
    n.includes('kbc-2') ||
    n.includes('kbc-11') ||
    n.includes('pgcp-6')
  ) {
    return OFFICIAL_PULSE_PHOTOS.COWPEA;
  }

  return null;
}

/**
 * Official verified farm oilseed harvest photos uploaded by the user.
 */
export const OFFICIAL_OILSEED_PHOTOS = {
  GROUNDNUT_PEANUT: '/produce/groundnut.jpg',
  SOYBEAN: '/produce/soybean.jpg',
  SUNFLOWER: '/produce/oilseeds/sunflower.jpg',
  SESAME: '/produce/oilseeds/sesame.jpg',
  SAFFLOWER: '/produce/oilseeds/safflower.jpg',
  NIGER: '/produce/oilseeds/niger.jpg',
  CASTOR: '/produce/oilseeds/castor.jpg',
  LINSEED: '/produce/oilseeds/linseed.jpg',
} as const;

/**
 * Matches verified oilseed crops to their exact official photo.
 */
export function matchOfficialOilseedPhoto(name?: string, _category?: string): string | null {
  if (!name) return null;
  const n = name.toLowerCase().trim();

  // 0a. Groundnut / Peanut (ಕಡಲೆಕಾಯಿ / ಶೇಂಗಾ)
  if (
    n.includes('groundnut') ||
    n.includes('peanut') ||
    n.includes('shenga') ||
    n.includes('kadalekai') ||
    n.includes('ಕಡಲೆಕಾಯಿ') ||
    n.includes('ಶೇಂಗಾ') ||
    n.includes('gkvk-') ||
    n.includes('tmv-2')
  ) {
    return OFFICIAL_OILSEED_PHOTOS.GROUNDNUT_PEANUT;
  }

  // 0b. Soybean (ಸೋಯಾಬೀನ್)
  if (
    n.includes('soybean') ||
    n.includes('soya') ||
    n.includes('ಸೋಯಾಬೀನ್') ||
    n.includes('js-335') ||
    n.includes('dsb-21')
  ) {
    return OFFICIAL_OILSEED_PHOTOS.SOYBEAN;
  }

  // 1. Sunflower (ಸೂರ್ಯಕಾಂತಿ)
  if (
    n.includes('sunflower') ||
    n.includes('suryakanti') ||
    n.includes('ಸೂರ್ಯಕಾಂತಿ') ||
    n.includes('kbsh-') ||
    n.includes('rsfh-130')
  ) {
    return OFFICIAL_OILSEED_PHOTOS.SUNFLOWER;
  }

  // 2. Sesame (ಎಳ್ಳು)
  if (
    n.includes('sesame') ||
    n.includes('ellu') ||
    n.includes('ಎಳ್ಳು') ||
    n.includes('gingelly') ||
    /\btil\b/.test(n) ||
    n.includes('navile-1') ||
    n.includes('tmv-3') ||
    n.includes('gkvk s-1')
  ) {
    return OFFICIAL_OILSEED_PHOTOS.SESAME;
  }

  // 3. Safflower (ಕುಸುಬೆ)
  if (
    n.includes('safflower') ||
    n.includes('kusube') ||
    n.includes('ಕುಸುಬೆ') ||
    n.includes('annigeri-2') ||
    n.includes('nari-6')
  ) {
    return OFFICIAL_OILSEED_PHOTOS.SAFFLOWER;
  }

  // 4. Niger (ಗುರೆಳ್ಳು / ಉಚ್ಚೆಳ್ಳು)
  if (
    n.includes('niger') ||
    n.includes('gurellu') ||
    n.includes('ucchellu') ||
    n.includes('ಗುರೆಳ್ಳು') ||
    n.includes('ಉಚ್ಚೆಳ್ಳು') ||
    n.includes('ramtil') ||
    n.includes('kbn-1') ||
    n.includes('kbn-2') ||
    n.includes('igp-76')
  ) {
    return OFFICIAL_OILSEED_PHOTOS.NIGER;
  }

  // 5. Castor (ಹರಳು)
  if (
    n.includes('castor') ||
    n.includes('haralu') ||
    n.includes('ಹರಳು') ||
    n.includes('dcs-9') ||
    n.includes('dch-177') ||
    n.includes('dch-519')
  ) {
    return OFFICIAL_OILSEED_PHOTOS.CASTOR;
  }

  // 6. Linseed / Flaxseed (ಅಗಸೆ)
  if (
    n.includes('linseed') ||
    n.includes('flaxseed') ||
    n.includes('flax seed') ||
    n.includes('agase') ||
    n.includes('ಅಗಸೆ') ||
    n.includes('alsi') ||
    n.includes('nl-97') ||
    n.includes('t-397')
  ) {
    return OFFICIAL_OILSEED_PHOTOS.LINSEED;
  }

  return null;
}

/**
 * Official verified farm plantation crop photos uploaded by the user.
 */
export const OFFICIAL_PLANTATION_PHOTOS = {
  COFFEE: '/produce/plantation/coffee.jpg',
  ARECANUT: '/produce/plantation/arecanut.jpg',
  COCONUT: '/produce/plantation/coconut.jpg',
  CASHEW: '/produce/plantation/cashew.jpg',
} as const;

/**
 * Matches verified plantation crops to their exact official photo.
 */
export function matchOfficialPlantationPhoto(name?: string, _category?: string): string | null {
  if (!name) return null;
  const n = name.toLowerCase().trim();

  // 1. Coffee (ಕಾಫಿ)
  if (
    n.includes('coffee') ||
    n.includes('kafi') ||
    n.includes('ಕಾಫಿ') ||
    n.includes('arabica') ||
    n.includes('s.795') ||
    n.includes('catimor')
  ) {
    return OFFICIAL_PLANTATION_PHOTOS.COFFEE;
  }

  // 2. Arecanut (ಅಡಿಕೆ)
  if (
    n.includes('arecanut') ||
    n.includes('areca nut') ||
    n.includes('betel nut') ||
    n.includes('adike') ||
    n.includes('ಅಡಿಕೆ') ||
    n.includes('supari') ||
    n.includes('shatamangala') ||
    n.includes('mangala') ||
    n.includes('sumangala') ||
    n.includes('mohitnagar')
  ) {
    return OFFICIAL_PLANTATION_PHOTOS.ARECANUT;
  }

  // 3. Coconut (ತೆಂಗು)
  if (
    n.includes('coconut') ||
    n.includes('tengu') ||
    n.includes('thengu') ||
    n.includes('ತೆಂಗು') ||
    n.includes('ತೆಂಗಿನ') ||
    n.includes('nariyal') ||
    n.includes('tiptur tall') ||
    n.includes('west coast tall')
  ) {
    return OFFICIAL_PLANTATION_PHOTOS.COCONUT;
  }

  // 4. Cashew (ಗೋಡಂಬಿ)
  if (
    n.includes('cashew') ||
    n.includes('godambi') ||
    n.includes('ಗೋಡಂಬಿ') ||
    n.includes('kaju') ||
    n.includes('ullal-') ||
    n.includes('vengurla-4')
  ) {
    return OFFICIAL_PLANTATION_PHOTOS.CASHEW;
  }

  return null;
}

/**
 * Official verified farm spice harvest photos uploaded by the user.
 */
export const OFFICIAL_SPICE_PHOTOS = {
  BLACK_PEPPER: '/produce/spices/black_pepper.jpg',
  CARDAMOM: '/produce/spices/cardamom.jpg',
  TURMERIC: '/produce/spices/turmeric.jpg',
  GINGER: '/produce/ginger.jpg',
  DRY_CHILLI: '/produce/spices/dry_chilli.jpg',
} as const;

/**
 * Matches verified spice crops to their exact official photo.
 */
export function matchOfficialSpicePhoto(name?: string, category?: string): string | null {
  if (!name) return null;
  const n = name.toLowerCase().trim();
  const c = (category || '').toLowerCase().trim();

  // 1. Black Pepper (ಕರಿಮೆಣಸು / ಕಾಳುಮೆಣಸು)
  if (
    n.includes('black pepper') ||
    n.includes('peppercorn') ||
    n.includes('karimenasu') ||
    n.includes('kalumenasu') ||
    n.includes('ಕರಿಮೆಣಸು') ||
    n.includes('ಕಾಳುಮೆಣಸು') ||
    n.includes('panniyur') ||
    n.includes('karimunda')
  ) {
    return OFFICIAL_SPICE_PHOTOS.BLACK_PEPPER;
  }

  // 2. Cardamom (ಏಲಕ್ಕಿ)
  if (
    n.includes('cardamom') ||
    n.includes('elakki') ||
    n.includes('yelakki') ||
    n.includes('ಏಲಕ್ಕಿ') ||
    n.includes('elaichi') ||
    n.includes('vazhukka')
  ) {
    return OFFICIAL_SPICE_PHOTOS.CARDAMOM;
  }

  // 3. Turmeric (ಅರಿಶಿನ)
  if (
    n.includes('turmeric') ||
    n.includes('arishina') ||
    n.includes('arisina') ||
    n.includes('ಅರಿಶಿನ') ||
    n.includes('haldi') ||
    n.includes('iisr pratibha') ||
    n.includes('pratibha')
  ) {
    return OFFICIAL_SPICE_PHOTOS.TURMERIC;
  }

  // 3b. Ginger (ಶುಂಠಿ)
  if (
    n.includes('ginger') ||
    n.includes('shunti') ||
    n.includes('ಶುಂಠಿ') ||
    n.includes('adrak') ||
    n.includes('maran') ||
    n.includes('varada')
  ) {
    return OFFICIAL_SPICE_PHOTOS.GINGER;
  }

  // 4. Dry Chilli / Red Chilli (ಒಣ ಮೆಣಸಿನಕಾಯಿ)
  if (
    n.includes('dry chilli') ||
    n.includes('dry chili') ||
    n.includes('red chilli') ||
    n.includes('red chili') ||
    n.includes('byadgi') ||
    n.includes('byadagi') ||
    n.includes('guntur') ||
    n.includes('ಒಣ ಮೆಣಸಿನಕಾಯಿ') ||
    (c === 'spices' && (n.includes('chilli') || n.includes('chili')))
  ) {
    return OFFICIAL_SPICE_PHOTOS.DRY_CHILLI;
  }

  return null;
}

/**
 * Official verified farm commercial crop photos uploaded by the user.
 */
export const OFFICIAL_COMMERCIAL_PHOTOS = {
  SUGARCANE: '/produce/sugarcane.jpg',
  COTTON: '/produce/cotton.jpg',
  TOBACCO: '/produce/commercial/tobacco.jpg',
} as const;

/**
 * Matches verified commercial crops to their exact official photo.
 */
export function matchOfficialCommercialPhoto(name?: string, _category?: string): string | null {
  if (!name) return null;
  const n = name.toLowerCase().trim();

  // 1. Sugarcane (ಕಬ್ಬು)
  if (
    n.includes('sugarcane') ||
    n.includes('kabbu') ||
    n.includes('ಕಬ್ಬು') ||
    n.includes('covc-') ||
    n.includes('co 86032')
  ) {
    return OFFICIAL_COMMERCIAL_PHOTOS.SUGARCANE;
  }

  // 2. Cotton (ಹತ್ತಿ)
  if (
    n.includes('cotton') ||
    n.includes('hatti') ||
    n.includes('ಹತ್ತಿ') ||
    n.includes('bollgard') ||
    n.includes('dhh-11')
  ) {
    return OFFICIAL_COMMERCIAL_PHOTOS.COTTON;
  }

  // 3. Tobacco (ತಂಬಾಕು)
  if (
    n.includes('tobacco') ||
    n.includes('tambaku') ||
    n.includes('ತಂಬಾಕು') ||
    n.includes('fcv virginia') ||
    n.includes('bidi tobacco')
  ) {
    return OFFICIAL_COMMERCIAL_PHOTOS.TOBACCO;
  }

  return null;
}

/**
 * Unified official produce photo matcher across all 8 categories.
 */
export function matchOfficialProducePhoto(name?: string, category?: string): string | null {
  return (
    matchOfficialFruitPhoto(name, category) ||
    matchOfficialVegetablePhoto(name, category) ||
    matchOfficialMilletPhoto(name, category) ||
    matchOfficialPulsePhoto(name, category) ||
    matchOfficialOilseedPhoto(name, category) ||
    matchOfficialPlantationPhoto(name, category) ||
    matchOfficialSpicePhoto(name, category) ||
    matchOfficialCommercialPhoto(name, category)
  );
}

export interface ProduceImageResult {
  url: string;
  source: 'seller' | 'ai_generated' | 'no_photo' | 'uploaded' | 'placeholder';
  isSellerProvided: boolean;
  isAiGenerated: boolean;
  isRepresentative: boolean;
  label: string;
}

/**
 * Validates whether an image URL is an authentic seller-provided photo.
 */
export function isSellerProvidedPhoto(url?: string | null): boolean {
  if (!url || typeof url !== 'string') return false;
  const trimmed = url.trim();
  if (trimmed.length === 0) return false;
  if (trimmed === 'null' || trimmed === 'undefined') return false;
  if (trimmed.startsWith('blob:')) return false;
  if (trimmed.includes('unsplash.com') || trimmed.includes('images.unsplash.com')) return false;

  // Uploaded produce photo endpoints, data URLs, or official fruit photos
  if (
    trimmed.includes('/produce-images/') ||
    trimmed.includes('/produce/') ||
    trimmed.startsWith('/produce') ||
    trimmed.startsWith('data:image/') ||
    trimmed.includes('/uploads/')
  ) {
    return true;
  }
  return false;
}

export function isAiGeneratedPhoto(url?: string | null): boolean {
  if (!url || typeof url !== 'string') return false;
  return url.includes('ai_gen_') || url.includes('pollinations.ai');
}

/**
 * Resolves an image URL to an absolute URL accessible by the frontend.
 */
export function toAbsoluteImageUrl(url?: string | null): string {
  if (!url || typeof url !== 'string') return '';
  const trimmed = url.trim();
  if (trimmed.startsWith('data:image/')) return trimmed;
  if (trimmed.startsWith('http://') || trimmed.startsWith('https://')) return trimmed;
  if (trimmed.startsWith('/api/')) {
    const apiBase = (import.meta.env.VITE_API_URL || 'http://localhost:8000/api').replace(/\/api\/?$/, '');
    return `${apiBase}${trimmed}`;
  }
  return trimmed;
}

/**
 * Deterministic produce image resolver:
 * 1. If produce is a fruit -> ALWAYS return the corresponding official harvest photo!
 * 2. If seller provided an authentic photo -> return it with label "Seller-provided photo".
 * 3. If generated by our AI produce image agent -> return it with label "AI Generated Crop Photo".
 * 4. Otherwise -> return clean "No photo uploaded" placeholder.
 */
export function resolveProduceImage(options: {
  name?: string;
  category?: string;
  imageUrl?: string | null;
}): ProduceImageResult {
  const { imageUrl, name, category } = options;

  // 1. Strict Fruit Check: Whenever a fruit is published or shown, use ONLY these photos!
  const fruitPhoto = matchOfficialFruitPhoto(name, category);
  if (fruitPhoto) {
    return {
      url: toAbsoluteImageUrl(fruitPhoto),
      source: 'seller',
      isSellerProvided: true,
      isAiGenerated: false,
      isRepresentative: false,
      label: 'Verified Farmer Harvest Photo',
    };
  }

  // 2. Strict Vegetable Check: Whenever a vegetable is published or shown, use ONLY these 12 photos!
  const vegPhoto = matchOfficialVegetablePhoto(name, category);
  if (vegPhoto) {
    return {
      url: toAbsoluteImageUrl(vegPhoto),
      source: 'seller',
      isSellerProvided: true,
      isAiGenerated: false,
      isRepresentative: false,
      label: 'Verified Farmer Vegetable Photo',
    };
  }

  // 3. Official Millet Check: Pearl, Foxtail, Little, Proso, Barnyard, Kodo, Browntop
  const milletPhoto = matchOfficialMilletPhoto(name, category);
  if (milletPhoto) {
    return {
      url: toAbsoluteImageUrl(milletPhoto),
      source: 'seller',
      isSellerProvided: true,
      isAiGenerated: false,
      isRepresentative: false,
      label: 'Verified Farmer Millet Photo',
    };
  }

  // 4. Official Pulse Check: Pigeon Pea/Tur, Bengal Gram/Chickpea, Green Gram/Moong, Black Gram/Urad, Horse Gram, Field Bean, Cowpea
  const pulsePhoto = matchOfficialPulsePhoto(name, category);
  if (pulsePhoto) {
    return {
      url: toAbsoluteImageUrl(pulsePhoto),
      source: 'seller',
      isSellerProvided: true,
      isAiGenerated: false,
      isRepresentative: false,
      label: 'Verified Farmer Pulse Photo',
    };
  }

  // 5. Official Oilseed Check: Sunflower, Sesame, Safflower, Niger, Castor, Linseed
  const oilseedPhoto = matchOfficialOilseedPhoto(name, category);
  if (oilseedPhoto) {
    return {
      url: toAbsoluteImageUrl(oilseedPhoto),
      source: 'seller',
      isSellerProvided: true,
      isAiGenerated: false,
      isRepresentative: false,
      label: 'Verified Farmer Oilseed Photo',
    };
  }

  // 6. Official Plantation Check: Coffee, Arecanut, Coconut, Cashew
  const plantationPhoto = matchOfficialPlantationPhoto(name, category);
  if (plantationPhoto) {
    return {
      url: toAbsoluteImageUrl(plantationPhoto),
      source: 'seller',
      isSellerProvided: true,
      isAiGenerated: false,
      isRepresentative: false,
      label: 'Verified Farmer Plantation Photo',
    };
  }

  // 7. Official Spice Check: Black Pepper, Cardamom, Turmeric, Dry Chilli
  const spicePhoto = matchOfficialSpicePhoto(name, category);
  if (spicePhoto) {
    return {
      url: toAbsoluteImageUrl(spicePhoto),
      source: 'seller',
      isSellerProvided: true,
      isAiGenerated: false,
      isRepresentative: false,
      label: 'Verified Farmer Spice Photo',
    };
  }

  // 8. Official Commercial Crop Check: Tobacco
  const commercialPhoto = matchOfficialCommercialPhoto(name, category);
  if (commercialPhoto) {
    return {
      url: toAbsoluteImageUrl(commercialPhoto),
      source: 'seller',
      isSellerProvided: true,
      isAiGenerated: false,
      isRepresentative: false,
      label: 'Verified Farmer Crop Photo',
    };
  }

  // 2. If seller provided an authentic photo
  if (isSellerProvidedPhoto(imageUrl)) {
    const isAi = isAiGeneratedPhoto(imageUrl);
    return {
      url: toAbsoluteImageUrl(imageUrl),
      source: isAi ? 'ai_generated' : 'seller',
      isSellerProvided: !isAi,
      isAiGenerated: isAi,
      isRepresentative: isAi,
      label: isAi ? 'AI Generated Crop Photo' : 'Seller-provided photo',
    };
  }

  return {
    url: NO_PHOTO_UPLOADED_PLACEHOLDER,
    source: 'no_photo',
    isSellerProvided: false,
    isAiGenerated: false,
    isRepresentative: false,
    label: 'No photo uploaded',
  };
}

/**
 * Backward compatibility alias for existing code calling getProduceImage
 */
export function getProduceImage(
  name?: string,
  category?: string,
  imageUrl?: string | null
): string {
  return resolveProduceImage({ name, category, imageUrl }).url;
}

export const FALLBACK_PHOTOS: Record<string, string> = {
  crop: NO_PHOTO_UPLOADED_PLACEHOLDER,
};

/**
 * Deterministic error fallback for <img> tags that prevents error loops.
 * Shows "Photo unavailable" when a known image fails to load.
 */
export function handleImageError(e: React.SyntheticEvent<HTMLImageElement, Event>) {
  const target = e.currentTarget;
  target.onerror = null; // Prevent infinite loop
  target.src = PHOTO_UNAVAILABLE_PLACEHOLDER;
}

/* ─────────────────────────────────────────────────────────────────────────────
   Durable Order Image Storage & Resolution
   Preserves the seller-provided image reference for order items
   ───────────────────────────────────────────────────────────────────────────── */

const ORDER_IMAGE_STORAGE_KEY = 'agro_order_image_refs_v2';

export interface StoredOrderImageRef {
  imageUrl?: string;
  source: 'seller' | 'no_photo';
  cropName?: string;
  listingId?: number | string;
}

/**
 * Persists a durable image reference for a newly placed order item in localStorage.
 * Strictly rejects temporary blob: URLs.
 */
export function saveOrderImageRef(orderId: number | string, ref: StoredOrderImageRef): void {
  try {
    const raw = localStorage.getItem(ORDER_IMAGE_STORAGE_KEY);
    const map: Record<string, StoredOrderImageRef> = raw ? JSON.parse(raw) : {};
    let cleanUrl = ref.imageUrl;
    if (cleanUrl && cleanUrl.startsWith('blob:')) {
      cleanUrl = undefined;
    }
    map[String(orderId)] = {
      ...ref,
      imageUrl: cleanUrl,
    };
    localStorage.setItem(ORDER_IMAGE_STORAGE_KEY, JSON.stringify(map));
  } catch {}
}

/**
 * Retrieves a saved order image reference from durable local storage.
 */
export function getOrderImageRef(orderId: number | string): StoredOrderImageRef | null {
  try {
    const raw = localStorage.getItem(ORDER_IMAGE_STORAGE_KEY);
    if (!raw) return null;
    const map: Record<string, StoredOrderImageRef> = JSON.parse(raw);
    return map[String(orderId)] || null;
  } catch {
    return null;
  }
}

/**
 * Resolves an image for an order item following the strict hierarchy:
 * 1. Saved order seller photo (persisted on the order record or in order storage).
 * 2. Exact linked listing by ID (listingsById[order.listing_id]).
 * (Never matches a listing by crop name alone).
 * 3. Neutral "No photo uploaded" placeholder when no seller-provided photo is known.
 */
export function resolveOrderImage(
  order: { id: number | string; listing_id?: number | string; crop_name?: string; image_url?: string },
  listingsById?: Record<string | number, { image_url?: string; crop_name?: string; category?: string }>
): ProduceImageResult {
  // Step 1: Check saved durable order image
  const storedRef = getOrderImageRef(order.id);
  if (storedRef && isSellerProvidedPhoto(storedRef.imageUrl)) {
    return {
      url: toAbsoluteImageUrl(storedRef.imageUrl),
      source: 'seller',
      isSellerProvided: true,
      isAiGenerated: false,
      isRepresentative: false,
      label: 'Seller-provided photo',
    };
  }

  if (isSellerProvidedPhoto(order.image_url)) {
    return {
      url: toAbsoluteImageUrl(order.image_url),
      source: 'seller',
      isSellerProvided: true,
      isAiGenerated: false,
      isRepresentative: false,
      label: 'Seller-provided photo',
    };
  }

  // Step 2: Check exact linked listing by ID (never by crop name alone)
  if (listingsById && order.listing_id !== undefined && order.listing_id !== null) {
    const key = String(order.listing_id);
    const linkedListing = listingsById[key] || listingsById[order.listing_id];
    if (linkedListing && isSellerProvidedPhoto(linkedListing.image_url)) {
      return {
        url: toAbsoluteImageUrl(linkedListing.image_url),
        source: 'seller',
        isSellerProvided: true,
        isAiGenerated: false,
        isRepresentative: false,
        label: 'Seller-provided photo',
      };
    }
  }

  // Step 3: No substitute photos: show "No photo uploaded"
  return {
    url: NO_PHOTO_UPLOADED_PLACEHOLDER,
    source: 'no_photo',
    isSellerProvided: false,
    isAiGenerated: false,
    isRepresentative: false,
    label: 'No photo uploaded',
  };
}
