// Lista y comportamiento del selector de países, COMPARTIDO entre index.html (la
// muestra gratis) y onboarding.html (activación, tras el pago) -- 17-sep-2026.
// Antes cada página tenía su propia copia de GEO_OPCIONES y su propia versión del
// toggle de chips: si mañana se agrega un país, o cambia el estilo del chip
// marcado, había que tocar los dos archivos y podían divergir sin que nadie lo
// notara. Ahora un solo lugar -- las dos páginas cargan este script (ver
// geo-paises-compartidos-check.sh, que falla si alguna deja de citarlo o si
// alguna vuelve a traer su propia lista hardcodeada).
//
// Orden: los mercados más grandes del ICP primero (México, Colombia, Argentina,
// Chile, Perú, España), después alfabético -- no alfabético puro.
// La misma lista, orden y atajo que app/prueba_campos.py del motor (un test allá los compara).
window.GEO_PAISES = [
  'México', 'Colombia', 'Argentina', 'Chile', 'Perú', 'España',
  'Bolivia', 'Costa Rica', 'Ecuador', 'El Salvador', 'Estados Unidos', 'Guatemala', 'Honduras',
  'Nicaragua', 'Panamá', 'Paraguay', 'Puerto Rico', 'República Dominicana',
  'Uruguay', 'Venezuela',
];
// Los que el atajo «Toda Latinoamérica» NO marca (7-dic-2026).
window.GEO_FUERA_DE_ATAJO = ['España', 'Estados Unidos'];

// Rótulos visibles (2-dic-2026, landing bilingüe): el VALOR que se manda sigue siendo el nombre en español (el motor filtra por ese texto); solo cambia lo que se lee.
window.GEO_ROTULOS = {
  'México': window.T('México'), 'Colombia': window.T('Colombia'), 'Argentina': window.T('Argentina'), 'Chile': window.T('Chile'), 'Perú': window.T('Perú'),
  'España': window.T('España'), 'Bolivia': window.T('Bolivia'), 'Costa Rica': window.T('Costa Rica'), 'Ecuador': window.T('Ecuador'),
  'El Salvador': window.T('El Salvador'), 'Estados Unidos': window.T('Estados Unidos'), 'Guatemala': window.T('Guatemala'), 'Honduras': window.T('Honduras'), 'Nicaragua': window.T('Nicaragua'),
  'Panamá': window.T('Panamá'), 'Paraguay': window.T('Paraguay'), 'Puerto Rico': window.T('Puerto Rico'),
  'República Dominicana': window.T('República Dominicana'), 'Uruguay': window.T('Uruguay'), 'Venezuela': window.T('Venezuela'),
};

// Normaliza para comparar (minúsculas, sin acentos) -- mismo criterio que
// app.prospecting.pipeline._norm_pais en outreach-engine, para que "Perú"/"peru"
// matcheen igual en los dos lados.
window.geoNorm = function (s) {
  return String(s || '').toLowerCase().normalize('NFD').replace(/[̀-ͯ]/g, '');
};

// Arma el HTML de los chips: "Toda Latinoamérica" (atajo, NUNCA se manda como
// valor propio -- ver geoInitChips) + un chip por país de GEO_PAISES. Si se pasa
// `sugerenciaCruda` (el texto que infirió el análisis de onboarding), marca con
// una etiqueta "sugerido" los países que aparecen ahí -- la muestra no tiene
// sugerencia, pasa '' y ningún chip la lleva.
window.geoChipsHTML = function (idTodas, sugerenciaCruda) {
  // «Estados Unidos Mexicanos» es México; el análisis también puede escribir EE.UU. en otras formas.
  var nv = window.geoNorm(sugerenciaCruda || '').replace(/estados unidos mexicanos/g, 'mexico')
    .replace(/united states|ee\.? ?uu\.?|\busa\b/g, 'estados unidos');
  var opts = window.GEO_PAISES.map(function (pais) {
    var sugerido = nv && nv.indexOf(window.geoNorm(pais)) !== -1;
    var latam = window.GEO_FUERA_DE_ATAJO.indexOf(pais) === -1;
    return '<label class="geo-chip"><input type="checkbox" class="geo-chk" value="' + pais + '"' + (latam ? ' data-latam' : '') + '>' +
      window.GEO_ROTULOS[pais] + (sugerido ? '<span class="geo-chip-sug">' + window.T('sugerido') + '</span>' : '') + '</label>';
  }).join('');
  return '<div class="geo-chips">' +
    '<label class="geo-chip geo-chip-todas"><input type="checkbox" id="' + idTodas + '">' + window.T('Toda Latinoamérica') + '</label>' +
    opts + '</div>' +
    '<div class="geo-hint geo-aviso" role="status" hidden>' + window.T('En España el envío en frío corre bajo tu responsabilidad, y la prueba gratis no busca allí.') + '</div>';
};

// Conecta, sobre chips YA en el DOM (después de insertar geoChipsHTML): el toggle
// visual (.geo-chip-on), el aviso de España y el sync del atajo "todas" (marca los de
// LatAm / se destilda solo si se destilda uno a mano). `onCambio(seleccionados)` es opcional -- se
// llama con la lista de valores marcados en cada cambio; si el caller ya relee
// `.geo-chk:checked` en otro momento (p.ej. al enviar el form), puede omitirse.
window.geoInitChips = function (idTodas, onCambio) {
  var todas = document.getElementById(idTodas);
  if (!todas) return;
  var chks = function () { return Array.prototype.slice.call(document.querySelectorAll('.geo-chk')); };
  var pintar = function (c) { c.parentElement.classList.toggle('geo-chip-on', c.checked); };
  var latam = function () { return chks().filter(function (c) { return c.hasAttribute('data-latam'); }); };
  var avisar = function () {
    var marcados = chks().filter(function (c) { return c.checked; }).map(function (c) { return c.value; });
    var aviso = document.querySelector('.geo-aviso');
    if (aviso) aviso.hidden = marcados.indexOf('España') === -1;
    if (onCambio) onCambio(marcados);
  };
  todas.addEventListener('change', function () {
    latam().forEach(function (c) { c.checked = todas.checked; pintar(c); });
    pintar(todas);
    avisar();
  });
  chks().forEach(function (c) {
    c.addEventListener('change', function () {
      pintar(c);
      todas.checked = latam().every(function (x) { return x.checked; });
      pintar(todas);
      avisar();
    });
  });
};
