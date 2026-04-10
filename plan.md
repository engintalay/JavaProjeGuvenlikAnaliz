## Plan: Dinamik Java Analiz + Modern GUI

Python tabanli, tree-sitter-java kullanan bir analiz araci gelistirilecek. Kullanici her calistirmada farkli proje klasoru verecek; arac once giris noktasini (main vb.) bulmaya calisacak, yoksa tum Java kodunu tarayacak. Problemli kodlar AST seviyesinde tespit edilecek. Sonuclar hem terminalde hem kalici rapor dosyalarinda saklanacak. Ayrica modern bir masaustu GUI (PySide6) ile analiz akisi gorsel olarak sunulacak.

1. Faz 1: CLI ve girdi dogrulama
2. Faz 2: tree-sitter parser ve giris noktasi/fallback
3. Faz 3: Guvenlik + CWE eslemeli kural motoru
4. Faz 4: JSON/TXT raporlama ve kalici kayit
5. Faz 5: PySide6 GUI ve arkaplan analiz iscisi
6. Faz 6: Testler ve fixture projeleri
