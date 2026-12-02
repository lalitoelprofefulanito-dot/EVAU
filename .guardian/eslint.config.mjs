// Guardián 4D · ESLint para apps de un solo archivo HTML (JS sin framework).
// Reglas elegidas para encontrar errores reales, no cuestiones de estilo.
import html from "eslint-plugin-html";
import nounsanitized from "eslint-plugin-no-unsanitized";
import globals from "globals";

export default [
  {
    files: ["**/*.html", "**/*.js"],
    plugins: { html, "no-unsanitized": nounsanitized },
    languageOptions: {
      ecmaVersion: "latest",
      sourceType: "script",
      globals: {
        ...globals.browser, ...globals.serviceworker,
        // Declarados a propósito: el motor de voz se publica como global y la librería QR revisa define/module con typeof
        VozAccesible: "readonly", define: "readonly", module: "readonly",
      },
    },
    rules: {
      // Errores reales (bloquean)
      "no-undef": "error",              // variable o función que no existe
      "no-dupe-keys": "error",          // misma clave dos veces en un objeto: la primera se pierde
      "no-unreachable": "error",        // código que nunca se ejecuta
      "no-self-compare": "error",
      "use-isnan": "error",
      "valid-typeof": "error",
      "no-dupe-else-if": "error",
      "no-duplicate-case": "error",
      "no-func-assign": "warn",       // EVAU envuelve encenderDictado a propósito
      // Señales (avisan, no bloquean)
      "no-empty": ["warn", { allowEmptyCatch: false }],   // Disfraz: catch vacío
      "no-redeclare": "warn",
      "no-unused-vars": ["warn", { args: "none", caughtErrors: "none" }],
      "no-unsanitized/property": "warn",                  // XSS por innerHTML
      "no-unsanitized/method": "warn",
    },
  },
];
