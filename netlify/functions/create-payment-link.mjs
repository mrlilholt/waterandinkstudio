const SUPABASE_URL = 'https://kkrmpckoxmzttqztzyeq.supabase.co';
const SUPABASE_PUBLISHABLE_KEY = 'sb_publishable_mNbLuOHTJiFi7OiMhvNrzA_MS7amww2';
const OWNER_EMAIL = 'waterandinkstudio@gmail.com';

const json = (body, status = 200) => new Response(JSON.stringify(body), {
  status,
  headers: { 'Content-Type': 'application/json' },
});

const stripeRequest = async (path, params, idempotencyKey) => {
  const secretKey = Netlify.env.get('STRIPE_SECRET_KEY');
  if (!secretKey) throw new Error('Stripe is not configured on the server.');
  const response = await fetch(`https://api.stripe.com/v1/${path}`, {
    method: 'POST',
    headers: {
      Authorization: `Bearer ${secretKey}`,
      'Content-Type': 'application/x-www-form-urlencoded',
      'Idempotency-Key': idempotencyKey,
    },
    body: new URLSearchParams(params),
  });
  const payload = await response.json();
  if (!response.ok) throw new Error(payload.error?.message || 'Stripe could not create checkout.');
  return payload;
};

const isOwner = async (request) => {
  const token = request.headers.get('Authorization')?.replace(/^Bearer\s+/i, '');
  if (!token) return false;
  const response = await fetch(`${SUPABASE_URL}/auth/v1/user`, {
    headers: {
      apikey: SUPABASE_PUBLISHABLE_KEY,
      Authorization: `Bearer ${token}`,
    },
  });
  if (!response.ok) return false;
  const user = await response.json();
  return user.email?.toLowerCase() === OWNER_EMAIL;
};

const readArtwork = async (request, artworkId) => {
  const legacy = /^legacy-[0-9]+$/.test(String(artworkId));
  const id = String(artworkId).replace(/^studio-/, '');
  if (!legacy && !/^[a-f0-9-]{36}$/.test(id)) throw new Error('Invalid artwork identity.');
  const headers = {apikey:SUPABASE_PUBLISHABLE_KEY,Authorization:request.headers.get('Authorization')};
  const base = legacy ? `legacy_artwork_links?legacy_number=eq.${artworkId.slice(7)}` : `artworks?id=eq.${id}`;
  const response = await fetch(`${SUPABASE_URL}/rest/v1/${base}&select=*`,{headers});
  if (!response.ok) throw new Error('Artwork stock read failed.');
  const [link] = await response.json();
  if (!legacy || !link) return link;
  const settingsResponse = await fetch(`${SUPABASE_URL}/rest/v1/legacy_artwork_settings?legacy_number=eq.${artworkId.slice(7)}&select=*`,{headers});
  if (!settingsResponse.ok) throw new Error('Legacy artwork stock read failed.');
  const [settings] = await settingsResponse.json();
  return {...link,availability:'available',is_published:true,...(settings||{})};
};

export default async (request) => {
  if (request.method !== 'POST') return json({ error: 'Method not allowed.' }, 405);
  if (!(await isOwner(request))) return json({ error: 'Unauthorized.' }, 401);

  try {
    const body = await request.json();
    if (body.action === 'inspect') {
      const row = await readArtwork(request, body.artworkId);
      if (!row || row.availability === 'sold' || row.is_published === false) return json({error:'Artwork is sold or unpublished; no checkout action permitted.'},409);
      if (!/^plink_[A-Za-z0-9]+$/.test(row.stripe_payment_link_id || '')) return json({error:'Saved Stripe link identity missing.'},409);
      const headers = {Authorization:`Bearer ${Netlify.env.get('STRIPE_SECRET_KEY')}`};
      const [linkResponse, itemsResponse] = await Promise.all([
        fetch(`https://api.stripe.com/v1/payment_links/${row.stripe_payment_link_id}`,{headers}),
        fetch(`https://api.stripe.com/v1/payment_links/${row.stripe_payment_link_id}/line_items?limit=100`,{headers})
      ]);
      if (!linkResponse.ok || !itemsResponse.ok) return json({error:'Stripe readback failed.'},502);
      const link = await linkResponse.json(), items = await itemsResponse.json();
      const item = items.data?.[0];
      const verified = link.active === true && link.url === row.stripe_payment_url && items.has_more === false && items.data.length === 1 && item.quantity === 1 && item.price?.unit_amount === row.price_cents && item.price?.currency === 'usd';
      return json({verified,active:link.active,checkoutUrl:link.url,stripePaymentLinkId:link.id,priceCents:item?.price?.unit_amount,currency:item?.price?.currency,oneOfOneLimit:link.restrictions?.completed_sessions?.limit || null});
    }
    const { title, description, imageUrl, priceCents, artworkId = '', stripeProductId = '', previousPaymentLinkId = '' } = body;
    if (!title || !imageUrl || !Number.isInteger(priceCents) || priceCents < 1) {
      return json({ error: 'Artwork title, image, and price are required.' }, 400);
    }

    if (artworkId) {
      const row = await readArtwork(request, artworkId);
      const legacy = /^legacy-[0-9]+$/.test(artworkId);
      const exactOwnerRefresh = row && previousPaymentLinkId && previousPaymentLinkId === row.stripe_payment_link_id && stripeProductId === row.stripe_product_id;
      if ((legacy && !row) || (row && (row.availability === 'sold' || row.is_published === false || (row.price_cents !== priceCents && !exactOwnerRefresh)))) return json({error:'Sold, unpublished or changed-price artwork cannot receive this checkout.'},409);
    }

    const stableId = String(artworkId || title).toLowerCase().replace(/[^a-z0-9_-]+/g, '-').slice(0, 140);
    const requestId = `${stableId}-${priceCents}`;
    if (previousPaymentLinkId) {
      await stripeRequest(`payment_links/${previousPaymentLinkId}`, { active: 'false' }, `water-ink-disable-${requestId}`);
    }
    const product = stripeProductId ? { id: stripeProductId } : await stripeRequest('products', {
      name: title,
      description: `${description || 'One-of-one original artwork from Water & Ink Studio.'} Artwork only; unframed. Free US shipping.`,
      'images[0]': imageUrl,
      'metadata[artwork_id]': artworkId,
    }, `water-ink-product-${stableId}`);
    const price = await stripeRequest('prices', {
      product: product.id,
      currency: 'usd',
      unit_amount: String(priceCents),
      'metadata[artwork_id]': artworkId,
    }, `water-ink-price-${requestId}`);
    const paymentLink = await stripeRequest('payment_links', {
      'line_items[0][price]': price.id,
      'line_items[0][quantity]': '1',
      'restrictions[completed_sessions][limit]': '1',
      'shipping_address_collection[allowed_countries][0]': 'US',
      'metadata[artwork_id]': artworkId,
    }, `water-ink-link-${requestId}`);
    return json({
      checkoutUrl: paymentLink.url,
      stripeProductId: product.id,
      stripePriceId: price.id,
      stripePaymentLinkId: paymentLink.id,
    });
  } catch (error) {
    return json({ error: error.message || 'Unable to create Stripe checkout.' }, 500);
  }
};

export const config = { path: '/api/create-payment-link' };
