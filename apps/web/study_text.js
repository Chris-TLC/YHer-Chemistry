// Display-only helpers. Never transform submitted answers, rich math, or source data.
(function () {
  "use strict";

  const sub = "₀₁₂₃₄₅₆₇₈₉";
  const sup = "⁰¹²³⁴⁵⁶⁷⁸⁹";
  // Restrict typography to complete, unambiguous neutral species. In particular,
  // don't interpret bare numbers before a charge as formula subscripts.
  const species = new Set((
    "H2 O2 N2 F2 Cl2 Br2 I2 O3 D2 D2O H2O H2O2 H2S SO2 SO3 NH3 NO2 N2O N2O4 " +
    "CO2 CH4 C2H4 C2H2 C2H6 C3H8 C6H6 CH3OH C2H5OH CH3COOH C6H12O6 HCHO " +
    "CHCl3 CCl4 CuCO3 AgNO3 K2CO3 N2H4 CH3OCH3 NH4HCO3 KIO3 C60 HCOOCH3 PH3 " +
    "HNO3 HNO2 H2SO4 H2SO3 H2CO3 H3PO4 CH3COONa NH4Cl NH4NO3 Na2CO3 NaHCO3 " +
    "Na2SO4 Na2SO3 Na2S Na2O Na2O2 Na2FeO4 Na2S2O3 NaNO3 NaNO2 CaCO3 CaCl2 " +
    "BaSO4 BaCO3 BaCl2 FeSO4 FeCl2 FeCl3 Fe2O3 Fe3O4 CuSO4 Cu2O CuCl2 " +
    "K2SO4 K2Cr2O7 KClO3 KMnO4 KNO3 MnO2 MgCl2 AlCl3 Al2O3 SiO2 CeO2 NH4F V2O5"
  ).split(" "));

  function chemistry(text) {
    return String(text)
      .replace(/_{5,}/g, "____")
      .replace(/\$\\xrightarrow\{\\Delta\}\$/g, "（加热）→")
      .replace(/(mol|g|kJ)([·⋅•])(L|dm|cm|mol)(?:-|−)([123])(?!\d)/g,
        (_, a, dot, b, n) => `${a}·${b}⁻${sup[n]}`)
      .replace(/(^|[^A-Za-z₀-₉])((?:mol|mL|L|g)?)([A-Z][A-Za-z0-9]*)(?![A-Za-z0-9₀-₉⁺⁻+−-])/g,
        (_, before, unit, token) => before + unit + (token === "NA" ? "Nₐ"
          : species.has(token) ? token.replace(/\d/g, n => sub[n]) : token));
  }

  function comparable(text) {
    return text.normalize("NFKC").replace(/\s/g, "").replace(/[−－]/g, "-");
  }

  function uniqueStem(paragraphs, options) {
    if (options.length < 2 || !paragraphs.length ||
        options.some(o => !/^[A-F]$/.test(o.key) || typeof o.value !== "string" || !o.value.trim())) {
      return paragraphs;
    }
    // Only remove a trailing sequence of plain text paragraphs, and only
    // if every key, value and position matches the actual answer controls.
    let end = paragraphs.length;
    let suffix = "";
    while (end > 1) {
      const row = paragraphs[--end];
      if (!Array.isArray(row) || row.some(n => n.kind !== "text")) break;
      suffix = row.map(n => n.text).join("") + suffix;
      if (!/^\s*A[.．、]/.test(suffix)) continue;
      const parts = suffix.trim().split(/([A-F])[.．、]/);
      if (parts.length === options.length * 2 + 1 && options.every((option, i) =>
        parts[2*i+1] === option.key && comparable(parts[2*i+2]) === comparable(option.value))) {
        return paragraphs.slice(0, end);
      }
      break;
    }
    return paragraphs;
  }

  function lines(text) {
    return chemistry(text).replace(/([^\n])(?=[A-D][．、]|[A-D]\.(?!\d))/g, "$1\n");
  }

  window.YHerStudyText = {chemistry, uniqueStem, lines};
})();
