# Änderungen

## 1.0.2
- Frisch gespielte Titel fehlten oft stundenlang: Music Assistant hält neue Analysen zuerst in einem Zwischenspeicher, den der Helfer bisher nicht gelesen hat. Jetzt liest er ihn mit (über eine kurzlebige Kopie, nur wenn es Neues gibt).

## 1.0.1
- Behoben: Seit Music Assistant 2.11 liegt die Klang-Analyse in einem neuen, gepackten Format vor („no such column: analysis_data“). Der Helfer liest jetzt beide Formate und holt nach der Umstellung einmal alles neu.

## 1.0.0
- Erste öffentliche Fassung als freiwilliger Zusatz zu JUKEIT.
