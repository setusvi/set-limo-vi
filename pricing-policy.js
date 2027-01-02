/* SET-2027-CHAUFFEUR-R4 — public indicative pricing only; no acceptance or payment. */
(function () {
  "use strict";
  const airportTiers = Object.freeze([Object.freeze({max:1,label:"1",oneWay:150}),Object.freeze({max:4,label:"2-4",oneWay:175}),Object.freeze({max:6,label:"5-6",oneWay:200})]);
  const airportRoundTripDiscount = 25;
  function airportTier(count) { return airportTiers.find(tier => count >= 1 && count <= tier.max); }
  function airportRateGuide(passengerCount) {
    const count = Number(passengerCount);
    const tier = Number.isInteger(count) ? airportTier(count) : undefined;
    if (tier) return "Standard airport transfers for " + count + (count===1?" passenger":" passengers") + ": $" + tier.oneWay + " one-way / $" + (tier.oneWay*2-airportRoundTripDiscount) + " round trip per vehicle (save $" + airportRoundTripDiscount + "). Select your route for the trip estimate.";
    return "Standard airport rates per vehicle (one-way / round trip): " + airportTiers.map(t => t.label + " passengers $" + t.oneWay + " / $" + (t.oneWay*2-airportRoundTripDiscount)).join("; ") + ". Select your route and passengers for the trip estimate.";
  }
  const chauffeurPackages = Object.freeze({3:375,4:500,5:550,6:650,7:725,8:800});
  const matchedLegacyDirectRate = 180;
  function preview(options) {
    const count = Number(options.passengerCount);
    if (Number.isInteger(count) && count > 6) return {kind:"review", reason:"Additional vehicle required. Request a coordinated quote."};
    if (options.service === "private-charter") {
      const hours = Number(options.hours);
      const price = Number.isInteger(hours) ? chauffeurPackages[hours] : undefined;
      if (!price || options.legs.length > 1 || options.legs.some(leg => leg.ready && !leg.known)) return {kind:"review", reason:"Request for Quote / Owner Review. Extended service or special coordination requires an individual quote."};
      const label=hours<=4 ? "Hourly chauffeur" : "Daily chauffeur";
      return {kind:"review", reason:label+": "+hours+" hours, $"+price+" per private vehicle (up to six passengers). Standard St. Thomas package; final quote and availability confirmed by SET."};
    }
    if (options.service === "event") {
      const hours = Number(options.hours);
      if (!Number.isInteger(hours) || hours < 3 || hours > 8 || options.extraStop || options.legs.length > 1 || options.legs.some(leg => leg.ready && !leg.known)) return {kind:"review", reason:"Request for Quote / Owner Review. Extended service or special coordination requires an individual quote."};
      return {kind:"review", reason:"Event service: "+hours+" hours, $"+(hours*125)+" per private vehicle (up to six passengers). Standard St. Thomas package; final quote and availability confirmed by SET."};
    }
    if (options.service !== "transfer" || options.extraStop) return {kind:"review", reason:"Request for Quote / Owner Review. Pricing depends on the itinerary and availability."};
    if (!Number.isInteger(count) || count < 1 || !options.legs.length || options.legs.some(leg => !leg.ready)) return {kind:"pending",reason:"Select pickup, drop-off and passengers to see the estimate."};
    if (options.legs.some(leg => !leg.known || leg.same)) return {kind:"review",reason:"Request for Quote / Owner Review. Special coordination or custom locations require confirmation."};
    if (options.legs.some(leg=>leg.airport) && !options.legs.every(leg=>leg.airport)) return {kind:"review",reason:"Request for Quote / Owner Review. Mixed itineraries require confirmation."};
    const airport = options.legs.every(leg=>leg.airport);
    if (!airport && count > 4) return {kind:"review",reason:"Request for Quote / Owner Review. Additional passengers on non-airport transfers require confirmation."};
    const baseRate=airport ? airportTier(count).oneWay : matchedLegacyDirectRate;
    const roundTripDiscount = airport && options.legs.length === 2 ? airportRoundTripDiscount : 0;
    return {kind:"estimate",baseRate,total:baseRate*options.legs.length-roundTripDiscount,roundMultiplier:options.legs.length,airport,roundTripDiscount};
  }
  window.SET_PUBLIC_PRICING = Object.freeze({version:"SET-2027-CHAUFFEUR-R4",airportRateGuide,preview});
})();
