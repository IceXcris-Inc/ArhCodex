# Publicarea controlată a documentelor

Biblioteca administrativă și materialele de lucru rămân private. Nu crea niciodată branch-uri sau PR-uri publice care includ documente în curs de aprobare, copii din biblioteca privată ori manifeste interne.

## Procedură

1. Fixează commitul sursă, verifică fidelitatea integrală și statutul juridic separat. Verifică drepturile textului și ale fiecărei planșe, imagini sau anexe. Legea 8/1996, art. 9 lit. b), privește textele oficiale; nu presupune că orice copie, material terț sau standard citat este liber.
2. Pregătește în afara checkout-ului public un pachet editorial curat: text Markdown, activele permise, metadate publice și manifestul privat de aprobare. Elimină note interne și legături private. Nu marca drept complet un document cu dependențe lipsă.
3. Manifestul privat are `schema_version: 1` și `entries`. Fiecare intrare conține:
   - `source`: commit Git fixat, path Markdown în sursă, SHA-256 al octeților sursă.
   - `approval`: decision = approved, reviewed_by, reviewed_at, scope = public_distribution.
   - `document`: metadatele publice, potrivit schema din scripts/check_public.py, inclusiv justificarea redistribuirii, hash-ul textului și lista opțională assets (path, sha256, rights_evidence).
   - `files`: mapare de la fiecare cale publică la calea relativă a fișierului revizuit din pachet.
   - `previous_sha256`: null pentru document nou; hash-ul public curent pentru înlocuirea explicit aprobată.
4. Din checkout-ul public actualizat, rulează:

```sh
python3 scripts/sync_approved.py --source-repo /path/to/private-checkout --manifest /path/to/private-review/manifest.json --output /path/to/new-candidate
```

Scriptul nu folosește rețeaua, nu citește credențiale, nu modifică sursa, nu face commit și nu publică. Rezultatul este un director separat care conține doar biblioteca propusă. Candidatul se inspectează înainte de copierea în checkout-ul public.

5. Într-un checkout public curat, înlocuiește biblioteca cu candidatul verificat, regenerează paginile, rulează verificările și examinează diff-ul integral înainte de push. Deschide PR doar după aprobarea redistribuirii tuturor fișierelor incluse. Integrează numai după CI verde și revizuire editorială.

```sh
python3 scripts/check_public.py
python3 scripts/build_catalog_page.py
python3 scripts/build_pages.py
python3 scripts/build_references.py --check
python3 -m unittest discover -s tests -v
git diff --check
```

Hashurile nu dovedesc singure legalitatea sau fidelitatea. Aprobarea trebuie să privească octeții exacți ai materialului public și sursa. Istoricul Git public nu poate fi retras complet din copii externe; nu publica niciodată întâi și verifica ulterior.

## Referințe externe

references.json conține exclusiv date bibliografice și URL-uri publice oficiale, nu transcrieri. Registrul este separat de library/catalog.json. Nu utiliza referințele ca substitut pentru corpusul validat.
