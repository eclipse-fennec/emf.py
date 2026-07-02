# EMFPy — Implementierungsplan

Python-Portierung von Eclipse EMF / Ecore, abgeleitet aus der TypeScript-Referenz
`EMFTs/emfts` (Struktur + getestetes Verhalten) und dem originalen Java-Quellcode
`learn/org.eclipse.emf` (Semantik im Zweifel).

## Eckdaten / Entscheidungen

| Thema | Entscheidung |
|---|---|
| Quelle der Wahrheit | TS-Impl für Struktur & Tests, Java-Referenz für jedes semantische Detail (gleichwertig) |
| API-Naming | Pythonic `snake_case` (siehe Namenskonvention), Konformität nur **semantisch** geprüft |
| Erste Phase | MVP-Kern zuerst (Dynamic EMF lauffähig), dann Serialisierung/Notify/Plugins |
| Dependencies | stdlib-only (`xml.etree`, `xml.sax`, `json`); `lxml` optional hinter Backend-Adapter |
| Python | 3.11+ (Typannotationen, `Self`, `match`) |

## Namenskonvention (TS/Java → Python)

Java/TS sind camelCase; wir mappen idiomatisch und dokumentieren die Regel einmalig:

- `eGet/eSet/eIsSet/eUnset` → `e_get/e_set/e_is_set/e_unset`
- `eClass()/eContainer()/eContents()/eAllContents()/eResource()` → `e_class()/e_container()/e_contents()/e_all_contents()/e_resource()`
- Java-Getter/Setter werden zu **Properties**: `getName()/setName()` → `.name`;
  `isContainment()` → `.containment`; `getDefaultValue()` → `.default_value`
- Sammlungs-Getter werden Properties/Methoden ohne `get`: `getEAllStructuralFeatures()` → `e_all_structural_features`
- Klassennamen bleiben EMF-konform: `EObject`, `EClass`, `BasicEObject`, `DynamicEObject`, `EList` …
- Notification-Eventtypen: `enum.IntEnum` (`NotificationType.SET = 1` …) — Werte 1:1 wie TS/Java

> Hinweis: Der `emfts-java-conformance-reviewer`-Agent prüft Verhalten/Semantik, nicht
> Methodennamen. Tests aus der TS-Suite dienen als Konformitäts-Orakel.

## Paket-Layout

```
EMFPy/
  pyproject.toml            # Hatchling/Setuptools, optional-deps: [lxml], [dev]
  src/emf/
    __init__.py             # Re-Export der öffentlichen API (Spiegel von src/index.ts)
    ecore/                  # Metamodell-Interfaces (ABCs) — Spiegel der Top-Level *.ts
      eobject.py            # EObject (ABC), InternalEObject
      enamed_element.py     # EModelElement, ENamedElement
      eclassifier.py        # EClassifier, EClass, EDataType, EEnum, EEnumLiteral
      efeature.py           # EStructuralFeature, EAttribute, EReference
      epackage.py           # EPackage, EFactory
      eoperation.py         # EOperation, EParameter
      eannotation.py        # EAnnotation
      egeneric_type.py      # EGenericType, ETypeParameter
    collections/
      elist.py              # EList / BasicEList / EObjectEList / Containment-EList
      emap.py               # EMap
    runtime/                # Konkrete Impls — Spiegel von src/runtime/Basic*.ts
      basic_eobject.py      # BasicEObject + DynamicEObject
      basic_eclass.py, basic_epackage.py, basic_efactory.py, ...
      datatype_registry.py
      eproxy.py
    notify/                 # Adapter, Notifier, Notification, EContentAdapter
    resource/               # URI, Resource, ResourceSet, BasicResource*, URIConverter
    serialization/
      json/                 # JSONResource, JSONSave, JSONLoad
      xmi/                  # XMLResource, XMLSave, XMLLoad, XMLHelper, XMLHandler
        backend.py          # Abstraktion: stdlib (default) ↔ lxml (optional)
    registry/               # PackageRegistry, PluginRegistry, ExtensionPoints, Decorators
    metamodel/              # Bootstrap: EcorePackage, XMLTypePackage, EcoreRegistry
    util/                   # EcoreUtil, type_guards (isinstance-Helfer)
  tests/                    # pytest-Port der vitest-Suite (Konformitäts-Orakel)
  examples/                 # Port von runtime-example / usage-example
```

## Phasen

### Phase 0 — Scaffolding  ✅ ABGESCHLOSSEN
- `pyproject.toml` (Paket `emf`, py3.11+), `pytest`, `ruff`, `mypy`, optional `lxml`/`dev` extras.
- Leeres Paketgerüst + `__init__.py`-Re-Exports.
- Test-Harness: pytest-Konfiguration, CI-Datei optional.
- **DoD:** ✅ `pip install -e .[dev]`, `pytest` (2 grün), `ruff` & `mypy --strict` sauber.

### Phase 1 — Kern-Metamodell + reflektive API (MVP)  ✅ ABGESCHLOSSEN

**Erledigt:** EObject-Basis + DynamicEObject, ENamedElement/EModelElement, EClassifier/
EClass/EDataType/EEnum/EEnumLiteral, EStructuralFeature/EAttribute/EReference (Opposite
metamodell-bidirektional), EPackage, EFactory, EOperation/EParameter, EAnnotation, EList
(+ Containment-/EObject-Varianten), EMap, minimales Notification-Modul, vordefinierte
Ecore-Datentypen. Dynamic EMF läuft vollständig. **69 Tests grün** (Port von EObject/EList/
EMap/Factory/DynamicModel), ruff & mypy --strict sauber.

**Anmerkungen:**
- `EAnnotation.details` als echte `EMap` (statt `dict`) → in Phase 2 erledigt (Entry-Klasse
  `EStringToStringMapEntry` aus dem Ecore-Bootstrap).
- Instanz-Opposite-Pflege (bidirektionale Konsistenz) → in der Politur-Phase erledigt
  (EMF `eInverseAdd`/`eInverseRemove`-Semantik inkl. Reparenting).

Ursprünglicher Plan:
Spiegelt: `EObject`, `ENamedElement`, `EClassifier`, `EClass`, `EDataType`, `EStructuralFeature`,
`EAttribute`, `EReference`, `EPackage`, `EFactory`, `EOperation`, `EParameter`, `EList`, `EMap`,
`runtime/Basic*`, `DataTypeRegistry`.
- ABCs der Interfaces (Verträge), konkrete `Basic*`-Klassen.
- `BasicEObject` + `DynamicEObject`: Feature-Storage (dict), `e_get/e_set/e_is_set/e_unset`,
  Containment-Tracking (`e_container`, `e_containment_feature`), `e_contents/e_all_contents`,
  Cross-References.
- `EList`: `MutableSequence`-Subklasse mit BasicEList / EObjectEList / Containment-Varianten
  (bidirektionale Container-/Opposite-Pflege).
- `EMap`, Default-Werte, Multiplizität.
- **Tests (Port):** `EObject`, `EList`, `EMap`, `Factory`, `DynamicModel`.
- **DoD:** Metamodell programmatisch bauen, Instanzen erzeugen, reflektiv lesen/schreiben,
  Containment navigieren — ohne Codegenerierung (Dynamic EMF).

### Phase 2 — Ecore-Bootstrap + Registries  ✅ ABGESCHLOSSEN
Spiegelt: `ecore/EcorePackage`, `ecore/EcoreRegistry`, `registry/PackageRegistry`.
- Selbstbeschreibendes Ecore-Metamodell (`EcorePackage`): alle Metaklassen-Literale
  (EObject … EStringToStringMapEntry) + Ecore-Datentypen, mit Attributen/Referenzen,
  Vererbungskette und `EcoreFactory`.
- Globale `PackageRegistry` (INSTANCE) mit URI-Auflösung + rekursiver Subpackage-Registrierung.
- `EcoreRegistry`-Accessoren. **`EAnnotation.details` jetzt echte `EMap`** (verschobener
  Phase-1-Punkt erledigt). **83 Tests grün**, ruff & mypy --strict sauber.
- **DoD:** ✅ `get_ecore_package()`-Literale verfügbar; Klassifizierer per URI auflösbar.

**Bewusst auf spätere Phasen verschoben:**
- `XMLTypePackage` (XMLType-Namespace/Datentypen) → Phase 6 (erst für XMI nötig).
- Metamodell-Objekte vollständig reflektiv (`e_get`/`e_set` auf die Python-Attribute mappen)
  → Serialisierungsphasen (Phase 5/6), die das verlangen.

### Phase 3 — Notification-System  ✅ ABGESCHLOSSEN
Spiegelt: `notify/Notification`, `Adapter`, `Notifier`, `EContentAdapter`.
- `Notification` (`IntEnum`-Eventtypen, `is_touch`/`is_reset`/`merge`) — bereits aus Phase 1.
- `Adapter` (ABC) + `AdapterImpl` + `AdapterInternal` + `is_adapter_internal`.
- `Notifier` (ABC) + `BasicNotifier`; **`EObject` ist jetzt ein `Notifier`** mit
  `e_adapter_add`/`e_adapter_remove` (inkl. REMOVING_ADAPTER-Event).
- `EContentAdapter` (rekursives An-/Abhängen entlang Containment; Resource/ResourceSet-Zweige
  per Duck-Typing für Phase 4 vorbereitet).
- Notifications voll verdrahtet: `e_set`/`e_unset` feuern SET/UNSET, `EList` feuert
  ADD/REMOVE/… und liefert an Adapter aus.
- **Tests (Port):** `Notification` (16 Fälle). **101 Tests grün**, ruff & mypy --strict sauber.
- **DoD:** ✅ Adapter empfangen SET/UNSET/ADD/REMOVE-Events; EContentAdapter folgt Containment
  automatisch (auch bei nachträglich hinzugefügten Kindern, da `EList` selbst notifiziert).

### Phase 4 — Resources & URI  ✅ ABGESCHLOSSEN
Spiegelt: `URI`, `Resource`, `ResourceSet`, `runtime/BasicResource*`, `EProxyImpl`.
- `URI` (immutabel, Parser/`resolve`/`deresolve` nach RFC 3986 + EMF-Anpassungen) —
  vollständige Resolve-/Deresolve-Tabelle der Vorlage grün.
- `Resource` (ABC) + `BasicResource`: Contents via `ResourceContentsEList` (pflegt
  `eResource`), URI-Fragmente (XPath `/0/1`, ID-Attribut, EMF `//Name`), Notifier,
  Fehler/Warnungen. `save`/`load` synchron (idiomatisch) — echte Serialisierung Phase 5/6.
- `ResourceSet` (ABC) + `BasicResourceSet` (delegierende Package-Registry mit Fallback auf
  die globale Registry), `SyntheticPackageResource`, `URIConverter`, `EProxyImpl`.
- `EObject.e_resolve_proxy` löst Cross-Resource-Proxys über das ResourceSet auf.
- Minimale `e_contents()`-Overrides auf `EPackage`/`EClass` für Containment-Navigation.
- **Tests (Port):** `URI`, `Resource`, `ExternalReference`. **197 Tests grün**, ruff & mypy
  --strict sauber.
- **DoD:** ✅ Resources verwalten Inhalte, Fragmente (XPath/ID/`//Name`) auflösen,
  Cross-Resource-Referenzen über die Registry/SyntheticPackageResource laden.

**Verschoben:** `Persistence`-Test (echtes JSON-Round-Trip) → Phase 5; Stream-IO im
`URIConverter` → Serialisierungsphasen.

### Phase 5 — JSON-Serialisierung  ✅ ABGESCHLOSSEN
Spiegelt: `json/JSONResource`, `JSONSave`, `JSONLoad`.
- `JSONSave`/`JSONLoad` über `json` (stdlib), emfjson-kompatibel: `eClass`-URI `nsURI#//Name`,
  Attribute als Primitive, Containment verschachtelt, Cross-Refs als `{"$ref": …}`,
  polymorphe Typen, `SERIALIZE_TYPE` (polymorphic/always), Forward-Reference-Auflösung
  inkl. `EProxyImpl` für externe/ungelöste Refs.
- `JSONResource` (id↔Objekt-Map, `save_to_string`/`load_from_string`) + `JSONResourceFactory`
  mit Auto-Registrierung der `.json`-Endung.
- **Tests (Port):** `JSON` (34 Fälle über alle Gruppen). **231 Tests grün**, ruff & mypy
  --strict sauber.
- **DoD:** ✅ Round-Trip Modell ↔ JSON inkl. Attribute, Containment, Cross-Referenzen,
  Polymorphie und Proxys.

**Hinweis:** `Persistence.test` nutzt `XMIResource` + `EcoreUtil` → gehört zu Phase 6/7
(nicht Phase 5, wie ursprünglich vermutet).

### Phase 6 — XMI/XML-Serialisierung (stdlib-Backend)  ✅ ABGESCHLOSSEN
Spiegelt: `xmi/XMLResource`, `XMLSave`, `XMLLoad`, `XMLHelper`, `XMLHandler`.
- **Reflektives Metamodell freigeschaltet** (vorher verschoben): `ReflectiveEObject`
  mappt EMF-Features ↔ Python-Attribute, `e_class()` löst über eine Metaklassen-Registry
  auf. Damit lädt/speichert XMI echte `.ecore`-Modelle (EPackage/EClass/EAttribute …).
- `XMLSave`/`XMISave` (String-Aufbau): NS-Deklarationen, Attribute, Containment-Elemente,
  `href`/`xsi:type`, `xmi:XMI`-Wrapper für >1 Roots, Intra-Resource-Fragmente.
- `XMLLoad`/`XMILoad` über **stdlib `xml.sax`** (Namespace-Parser) → `XMLHandler`/`XMIHandler`
  (Stacks, `xsi:type`-Erzeugung, Forward-Refs, Proxys, `#//Name`-Auflösung).
- `XMLHelper` (Prefixe, Feature-Kinds, reflektives `set_value`), `XMLResource`/`XMIResource`
  + Factories, Auto-Registrierung `.xmi`/`.ecore`/`.xml`.
- **Tests (Port):** `XMI`, `XMISave`, `XMILoad`, `Persistence`. **255 grün, 2 skip**;
  ruff & mypy --strict sauber.
- **DoD:** ✅ `.ecore`/`.xmi` laden und kompatibel zurückschreiben (Round-Trip verifiziert).

**Bewusst verschoben:**
- `EcoreUtil.resolveAll` → Phase 7 (erledigt). `XMLTypePackage` nur für den speziellen
  XMLType-Datentyp-Fall nötig (nicht im portierten Subset).
- Instanz-Opposite-Pflege → in der Politur-Phase erledigt.

**lxml-Backend:** Schreiben/Lesen läuft komplett über die stdlib; ein optionaler lxml-Pfad
ist nicht nötig geworden und bleibt offen, falls exakter Roundtrip/Performance gefragt ist.

### Phase 7 — Registry/Plugin-System + Util  ✅ ABGESCHLOSSEN
Spiegelt: `registry/Decorators`, `ExtensionPoints`, `PluginRegistry`, `util/EcoreUtil`, `util/TypeGuards`.
- `EcoreUtil` (resolve/resolve_all, copy, get_root_container, is_ancestor, is_instance,
  is_super_type_of, get_all_contents, create, get_uri) — Cross-Resource-`resolve_all` verifiziert.
- `type_guards` als `isinstance`-Helfer (`is_eclass`/`is_ereference`/… + is_instance_of/
  as_instance_of/filter_by_type), via `TypeGuard` typsicher.
- `PluginRegistry` (Singleton, Extension-Points/Extensions/Listener/Schema-Validierung),
  `ExtensionPoints` + Standard-Points, Decorators (`register_package`/`dynamic_package`/
  `register_factory`/`uri_mapping`/`emf_plugin` + `scan_and_register_plugins`).
- Nebenbei behoben: vertauschte `URI.resolve`-Argumente in der Proxy-Auflösung;
  `set_resource_set` registriert die Resource jetzt im ResourceSet (EMF-konform, nötig für
  Cross-Resource-Auflösung).
- **Tests:** `test_ecore_util`, `test_type_guards`, `test_plugin_registry`. **272 grün, 1 skip**;
  ruff & mypy --strict sauber.
- **DoD:** ✅ Decorators funktionieren; EcoreUtil-Helfer verfügbar; `resolve_all` löst
  Cross-Resource-Proxys.

### Phase 8 — Politur & Konformität  ✅ ABGESCHLOSSEN
- Examples portiert: `examples/runtime_example.py`, `usage_example.py`,
  `plugin_system_example.py` (laufen end-to-end, per Smoke-Test abgesichert).
- README finalisiert (Feature-Liste, Quickstart, Beispiel-Verweise).
- Konformitäts-Review: **CONFORMANT** (keine kritischen Befunde); Minor-Befund zur
  einwertigen Proxy-Auflösung behoben.
- **Instanz-Opposite-Pflege implementiert** (EMF `eInverseAdd`/`eInverseRemove`, inkl.
  Reparenting; `test_opposite.py`) — letzter offener Punkt geschlossen.
- **DoD:** ✅ **284 Tests grün, 0 skip**; ruff & mypy --strict sauber; Beispiele laufen.

## Test-Strategie
Die vitest-Suite (~8.800 Zeilen) ist das Konformitäts-Orakel. Jede Phase portiert ihre
zugehörigen Tests 1:1 nach pytest, **bevor** sie als fertig gilt. Damit ist „verhaltensgleich
zur TS-Referenz" objektiv prüfbar, unabhängig vom snake_case-Naming.

## Risiken / offene Punkte
- **EList** ist das komplexeste Einzelstück (1031 Zeilen TS) — bidirektionale Opposite-/
  Container-Pflege + Notifications. Früh und gründlich testen.
- **Ecore-Bootstrap** (selbstbeschreibend) ist fehleranfällig; Feature-IDs exakt gegen Java.
- **XMI-Roundtrip-Treue**: stdlib erhält Formatierung/Reihenfolge nur begrenzt — daher das
  optionale lxml-Backend als Ausweichpfad.
- **TS-Vereinfachungen**: TS-Impl lässt teils Verhalten weg (z. B. `merge`/`featureID`); im
  Zweifel gilt die Java-Semantik.
