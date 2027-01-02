(function () {
  var words = {
    en: ["Type of medicine","Pill","Tablet","Sachet","Cream","Ear Drop","Eye Drop","Lotion","Medicine Bottle","Asthma Inhaler"],
    zh: ["药物类型","药丸","药片","药包","药膏","滴耳液","滴眼液","洗剂","药水","哮喘吸入器"],
    ms: ["Jenis ubat","Pil","Tablet","Uncang","Krim","Titis telinga","Titis mata","Losen","Ubat botol","Alat sedut asma"],
    ta: ["மருந்தின் வகை","குளிகை","மாத்திரை","பொட்டலம்","கிரீம்","காது சொட்டு மருந்து","கண் சொட்டு மருந்து","லோஷன்","மருந்து பாட்டில்","ஆஸ்துமா இன்ஹேலர்"]
  };
  var keys = ["pill","tablet","sachet","cream","eardrop","eyedrop","lotion","bottle","inhaler"];
  function set(el, text) { if (el && el.textContent !== text) el.textContent = text; }
  function apply() {
    var w = words[(document.documentElement.lang || "en").slice(0, 2).toLowerCase()] || words.en;
    document.querySelectorAll('select[name="kind"]').forEach(function (s) {
      set(s.previousElementSibling, w[0]);
      keys.forEach(function (k, i) { set(s.querySelector('option[value="' + k + '"]'), w[i + 1]); });
    });
  }
  document.addEventListener("DOMContentLoaded", apply);
  new MutationObserver(apply).observe(document.documentElement, {attributes: true, attributeFilter: ["lang"]});
  apply();
})();
