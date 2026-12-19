# translations.py - Multi-language support for Gas Flow Calculator V5

# Current language setting
_current_lang = "tr"

# Translation dictionaries
TRANSLATIONS = {
    "tr": {
        # App Title
        "app_title": "Doğal Gaz Hesaplayıcı",
        
        # Menu - File
        "menu_file": "Dosya",
        "menu_save_project": "Projeyi Kaydet (JSON)",
        "menu_load_project": "Proje Aç (JSON)",
        "menu_exit": "Çıkış",
        
        # Menu - Update
        "menu_update": "Güncelleme",
        "menu_check_updates": "Güncellemeleri Kontrol Et",
        "menu_download_latest": "Son Sürümü İndir",
        "menu_apply_update": "Zip'ten Güncellemeyi Uygula...",
        "menu_update_config": "Güncelleme Yapılandırması...",
        
        # Menu - Language
        "menu_language": "Dil",
        "lang_turkish": "Türkçe",
        "lang_english": "English",
        "menu_view": "Görünüm",
        "theme_light": "Açık Tema",
        "theme_dark": "Koyu Tema",
        "theme_contrast": "Yüksek Kontrast",
        
        # Tabs
        "tab_calculation": "Hesaplama",
        "tab_logs": "İşlem Günlüğü",
        
        # Sections
        "section_gas_mixture": "1. Gaz Karışımı",
        "section_process_conditions": "2. Proses Koşulları",
        "section_pipe_properties": "3. Boru ve Hat Özellikleri",
        "section_design_criteria": "Tasarım Kriterleri (Min. Çap Hesabı)",
        "section_fittings": "Boru Elemanları (Adet)",
        "toggle_fittings_show": "▶ Boru Elemanlarını Göster",
        "toggle_fittings_hide": "▼ Boru Elemanlarını Gizle",
        
        # Gas Section
        "gas_search": "Gaz Ara:",
        "btn_add_gas": "Ekle",
        "gas_total": "Toplam:",
        "composition_type": "Bileşim Türü:",
        "mol_percent": "Mol %",
        "mass_percent": "Kütle %",
        "gas_preset": "Hazır Karışım:",
        "gas_preset_select": "-- Seçiniz --",
        
        # Process Section
        "inlet_pressure": "Giriş Basıncı:",
        "temperature": "Sıcaklık:",
        "flow_rate": "Akış Miktarı:",
        "calc_target": "Hesaplama Hedefi:",
        "thermo_model": "Model:",
        "flow_type": "Akış Tipi:",
        
        # Calculation Targets
        "target_pressure_drop": "Çıkış Basıncı",
        "target_max_length": "Maksimum Uzunluk",
        "target_min_diameter": "Minimum Çap",
        
        # Flow Types
        "flow_incompressible": "Sıkıştırılamaz",
        "flow_compressible": "Sıkıştırılabilir",
        
        # Pipe Section
        "material": "Malzeme:",
        "length": "Uzunluk (m):",
        "outer_diameter": "Dış Çap (mm):",
        "wall_thickness": "Et Kalınlığı (mm):",
        "nps": "NPS:",
        "schedule": "Schedule:",
        "smys": "SMYS (MPa):",
        "target_outlet_pressure": "Hedef Çıkış Basıncı:",
        "max_velocity": "Maks. Hız (m/s):",
        "design_pressure": "Tasarım Basıncı:",
        "factor_f": "Tasarım Faktörü (F):",
        "factor_e": "Boyuna Bağlantı Faktörü (E):",
        "factor_t": "Sıcaklık Derating Faktörü (T):",
        "unit_weight": "Birim Ağırlık (API 5L):",
        "label_selected_pipe": "Seçilen Boru",
        "label_limit_velocity": "Limit Hız",
        "label_alternative_options": "Alternatif Seçenekler",
        "label_no_pipe_found": "Uygun Boru Yok",
        "label_mass_flow": "Kütlesel Debi",
        "opt_lowest_weight": "En Düşük Ağırlığa Göre Optimize Et",
        "fast_calc": "Hızlı Hesaplama (Büyükleri Atlama)",
        
        # Results Section
        "results_summary": "Özet Tablo",
        "results_schematic": "Sistem Şeması",
        "results_report": "Detaylı Rapor",
        
        # Buttons
        "btn_calculate": "HESAPLA",
        
        # Schematic Labels
        "schematic_inlet": "GİRİŞ",
        "schematic_outlet": "ÇIKIŞ",
        "schematic_pending": "Hesaplama Bekleniyor",
        "schematic_calculating": "Hesaplanıyor...",
        "schematic_completed": "Hesaplama Tamamlandı",
        "schematic_error": "Hesaplama Hatası",
        
        # Log Section
        "log_filter": "Filtre:",
        "log_all": "Tümü",
        "log_info": "INFO",
        "log_error": "ERROR",
        "btn_clear_logs": "Temizle",
        
        # Messages
        "msg_program_started": "PROGRAM BAŞLATILDI",
        "msg_version": "Uygulama sürümü",
        
        # Validation
        "validation_add_gas": "En az bir gaz bileşeni eklemelisiniz.",
        
        # Gas Composition
        "gas_composition_warning": "Gaz bileşimi toplamı",
        
        # Updates
        "update_checking": "Güncellemeler kontrol ediliyor...",
        "update_config_error": "Güncelleme yapılandırması eksik veya bağlantı hatası.",
        "update_new_version": "Yeni sürüm bulundu",
        "update_changes": "Değişiklikler",
        "update_download_ask": "İndirmek ister misiniz?",
        "update_available": "Güncelleme Mevcut",
        "update_up_to_date": "Uygulamanız güncel.",
        "update_downloading": "Son sürüm indiriliyor...",
        "update_downloaded": "Dosya indirildi",
        "update_download_cancelled": "Güncelleme indirme işlemi iptal edildi.",
        "update_private_repo_skip": "Otomatik güncelleme kontrolü atlandı. Private repo için GitHub token gerekli.",
        "update_apply_ask": "Şimdi güncellemeyi uygulamak ister misiniz?",
        "update_later": "Daha sonra 'Zip'ten Güncellemeyi Uygula...' menüsünden uygulayabilirsiniz.",
        "update_no_asset": "İndirilebilir bir varlık bulunamadı.",
        "update_exe_ready": "İndirilen dosya bir .exe güncellemesidir. Mevcut programı kapatıp indirilen dosyayı çalıştırarak kurulumu tamamlayabilirsiniz.",
        "update_open_folder_ask": "İndirilen dosyanın bulunduğu klasör açılsın mı?",
        
        # Dialogs
        "dialog_update": "Güncelleme",
        "dialog_info": "Bilgi",
        "dialog_error": "Hata",
        
        # Tooltips
        "tooltip_factor_f": "Genellikle 0.72 (Sınıf 1 için)",
        "tooltip_factor_e": "Genellikle 1.0 (Dikişsiz veya ERW)",
        "tooltip_factor_t": "Sıcaklık Derating Faktörü (T)\n1.00 (<= 121°C)\n0.967 (135°C)\n0.933 (149°C)",
        
        # Language Change
        "lang_change_title": "Dil Değişikliği",
        "lang_change_message": "Dil değişikliği için uygulamayı yeniden başlatmanız gerekiyor.",
        "lang_restart_now": "Şimdi yeniden başlatılsın mı?",
        
        # Log Headers
        "log_time": "Zaman",
        "log_level": "Seviye",
        "log_message": "Mesaj",
        
        # Report
        "report_saved": "Rapor kaydedildi.",
        "dialog_success": "Başarılı",
        
        # Gas selection
        "select_gas": "Gaz Seçin",
        "delete": "Sil",
        
        # Results table
        "result_parameter": "Parametre",
        "result_value": "Değer",
        "result_unit": "Birim",
        "results_profile_data": "Akış Profili",
        "results_charts": "Grafikler",
        "export_csv": "CSV'ye Aktar",
        "col_distance": "Mesafe (m)",
        "col_pressure": "Basınç (Pa)",
        "col_velocity": "Hız (m/s)",
        "warning_choked": "DİKKAT: Akış boğulma noktasına çok yakın veya sonik hızı aşmak üzere (Mach > 0.8)! Çapı artırmayı değerlendirin.",
        
        # Project
        "project_saved": "Proje kaydedildi.",
        "project_loaded": "Proje yüklendi.",
        "save_error": "Kaydetme hatası",
        "load_error": "Yükleme hatası",
        
        # Results panel
        "calculation_results": "Hesaplama Sonuçları",
        "calculating_progress": "Hesaplanıyor... %{pct}",
        "show_graphs": "Grafikleri Göster",
        "save_report": "Raporu Kaydet",
        
        # Advanced Mode
        "menu_advanced_mode": "🔬 Gelişmiş Mod (Empirik / Erozyon / Isı)",
        
        # Empirical / Erosion
        "label_erosion_velocity": "Erozyon Hız Limiti (API RP 14E)",
        "label_actual_velocity": "Gerçek Hız",
        "label_empirical_comparison": "Empirik Model Karşılaştırması",
        
        # Menu - Help
        "menu_help": "Yardım",
        "menu_user_settings": "Kullanıcı Ayarları...",
        "menu_user_guide": "Kullanım Kılavuzu",
        "menu_about": "Hakkında",
        
        # About Dialog
        "about_title": "Hakkında",
        "about_description": "Gaz akış, basınç kaybı ve boru mukavemet hesaplamalarını mühendislik standartlarına göre yapan hesaplama aracı.",
        "dont_show_again": "Bir daha gösterme",
        
        # Project

        # User Guide
        "guide_title": "Kullanım Kılavuzu",
        "guide_content": """KULLANIM KILAVUZU
=================

Program, gaz akış, basınç kaybı ve boru mukavemet hesaplamalarını mühendislik standartlarına göre yapar.

1.  GAZ KARIŞIMI:
    • Bileşenleri seçip yüzdeleri girin
    • Canlı Arama ile gaz listesini kolayca filtreleyebilirsiniz
    • Bileşim Türü (Mol % / Kütle %) seçimi yapın

2.  GİRİŞ KOŞULLARI:
    • Giriş Basıncı, Sıcaklık ve birimlerini seçin

3.  AKIŞ VE TASARIM KRİTERLERİ:
    • Akış Değeri ve Maks. Hız limitini girin
    • Tasarım Basıncı, Malzeme ve ASME B31.8 tasarım faktörlerini (F, E, T) belirleyin
    • Bu veriler, boru mukavemet kontrolü için kritik öneme sahiptir

4.  HESAPLAMA SEÇENEKLERİ:
    • Akışkan Özelliği: Akışkanın boru boyunca yoğunluk değişimini ihmal edip 
      etmeyeceğinizi seçin. Uzun boru hatları için "Sıkıştırılabilir" seçilmelidir.
    • Termodinamik Model: Gaz özelliklerini hesaplamak için kullanılacak 
      matematiksel modeli seçin (Örn: Peng-Robinson veya CoolProp).
    • Hesaplanacak Değer:
        - Çıkış Basıncı: Belirtilen uzunluk için çıkış basıncını hesaplar.
        - Maksimum Uzunluk: Giriş ve istenen çıkış basıncı arasındaki 
          maksimum boru uzunluğunu hesaplar.
        - Minimum Çap: Hız limiti ve tasarım basıncına göre en hafif 
          ticari boruyu seçer (ASME B36.10M listesi taranır).

5.  BORU GEOMETRİSİ VE ELEMANLARI:
    • Çap / Et Kalınlığı: Sadece "Çıkış Basıncı" ve "Maksimum Uzunluk" 
      modlarında kullanılır.
    • Boru Elemanları: Boru hattındaki valf ve dirsek gibi ekipmanlardan 
      kaynaklanan lokal kayıpları hesaplamak için adetlerini girin.
    • Kv/Cv girişleri: Küresel vanaların K-faktörünü daha hassas 
      hesaplamaya yarar.

6.  PROGRAM LOGLARI SEKMESİ:
    • Tüm iterasyonlar, kritik kararlar ve hatalar bu sekmede 
      zaman damgasıyla takip edilebilir.
    • Filtre seçenekleri ile sadece belirli seviyeleri görüntüleyebilirsiniz.

NOTLAR:
• Virgül ve nokta ile ondalık sayı girişi desteklenir.
• Hesaplama sırasında ilerleme durumu takip edilebilir.
• Sonuçlar tabloda, şemada ve detaylı rapor olarak görüntülenebilir.
• Proje kaydetme/yükleme ile çalışmalarınızı saklayabilirsiniz.
""",
        
        # Schematic
        "schematic_title_pd": "Basınç Düşümü Analizi",
        "schematic_title_ml": "Maksimum Uzunluk Analizi",
        "schematic_title_md": "Minimum Çap Seçimi",
        "schematic_weight": "Ağırlık",
        "schematic_limit": "limit",
        "schematic_laminar": "Laminar",
        "schematic_transitional": "Geçiş",
        "schematic_turbulent": "Türbülanslı",
        "schematic_pipe_wt": "et",
        "schematic_fitting": "Eleman",
        
        # Real-time Validation
        "val_invalid_format": "Geçersiz sayı formatı",
        "val_min_value": "Minimum değer",
        "val_max_value": "Maksimum değer",
        "val_no_zero": "Değer sıfır olamaz",
        "val_no_negative": "Değer negatif olamaz",
        
        # Charts
        "chart_distance": "Mesafe (m)",
        "chart_pressure": "Basınç (bar)",
        "chart_velocity": "Hız (m/s)",
        "chart_pressure_profile": "Hat Boyunca Basınç Değişimi",
        "chart_velocity_profile": "Hat Boyunca Hız Değişimi",
        
        # Program Details
        "program_details_title": "Program Detayı ve Referanslar",
        "program_details_content": """PROGRAM DETAYI VE REFERANSLAR
=============================

Bu program, Gaz Kompresörleri, Pompalar, Turbo Makinalar ve Akışkanlar Mekaniği alanındaki uzmanlığınızı yansıtacak şekilde tasarlanmıştır.

KULLANILAN TEMEL PRENSİPLER:

1.  AKIM ANALİZİ:
    • Hız Kriteri: Hız kontrolü için minimum gerekli iç çap hesaplanır:
        A_min = Q_akt / v_max
    • Sürtünme Faktörü (f): Darcy-Weisbach denklemi için Colebrook-White 
      korelasyonunun iteratif çözümü kullanılır.
    • Basınç Kaybı (ΔP): Darcy-Weisbach denklemi ve lokal kayıp katsayıları (ΣK):
        ΔP_toplam = f × (L/D_i) × (ρ×v²/2) + ΣK × (ρ×v²/2)
    • Sıkıştırılabilir Akış: İzotermal akış varsayımı altında ortalama 
      koşulların iteratif çözümü.

2.  TERMODİNAMİK MODELLER (Z, ρ, Cp, μ Hesaplamaları):
    • CoolProp (Yüksek Hassasiyet): Helmholtz Serbest Enerji denklemlerine 
      dayalı, en yüksek doğruluk seviyesinde termodinamik özellik hesaplaması 
      yapar. Viskozite hesaplamasındaki kritik nokta hataları, Lee-Kesler/LBC 
      korelasyonlarına dayalı kaba tahmin ile güvenli bir şekilde aşılır.
    • Peng-Robinson (PR EOS): Hidrokarbon işleme endüstrisinde faz denge ve 
      yoğunluk hesaplamaları için Kübik Durum Denklemi standardıdır.
    • Soave-Redlich-Kwong (SRK EOS): PR'a alternatif olarak kullanılan bir 
      diğer yaygın Kübik Durum Denklemi.
    • Pseudo-Critical (Kay's Rule): Karışımın sahte-kritik noktalarını 
      belirleyerek Z faktörünü Standing-Katz diyagramı korelasyonları ile 
      tahmin eden, hızlı mühendislik kestirim modelidir.

3.  BORU MUKAVEMETİ VE SEÇİMİ:
    • Boru Et Kalınlığı (ASME B31.8 - Gaz İletim): 
      Gerekli minimum et kalınlığı (Hoop Stress için):
        t_gerekli = (P_tasarım × D_d) / (2 × SMYS × F × E × T)
      
      P_tasarım: Tasarım Basıncı (Gauge)
      D_d: Dış Çap
      SMYS: Malzemenin Akma Dayanımı
      F, E, T: ASME B31.8 tasarım faktörleri
      
    • Ticari Boru Seçimi: ASME B36.10M-2018 standardına göre listelenen tüm 
      ticari NPS ve Schedule'lar denenir ve hem hız kriterini hem de 
      mukavemet kriterini sağlayan en küçük boru seçilir.

REFERANSLAR:
• ASME B31.8 (Gas Transmission and Distribution Piping Systems)
• ASME B36.10M (Welded and Seamless Wrought Steel Pipe)
• CoolProp Documentation (EOS implementations for fluid properties)
• Peng, D.-Y.; Robinson, D. B. (1976). Ind. Eng. Chem. Fundam., 15(1), 59-64.
• Soave, G. (1972). Chem. Eng. Sci., 27(6), 1197-1203.
        • Kay, W.B. (1936). Ind. Eng. Chem., 28(9), 1014-1019.
""",

        ################################
        # Rapor Bölümleri / Report Sections
        ################################
        "report_title": "=== HESAPLAMA SONUCU ===",
        "report_target_pressure_drop": "Hedef: Cikis Basinci",
        "report_target_max_length": "Hedef: Maksimum Uzunluk",
        "report_target_min_diameter": "Hedef: Minimum Cap Secimi",
        "report_phase_section": "=== FAZ DURUMU ===",
        "report_phase_section_warn": "=== FAZ DURUMU [UYARI] ===",
        "report_composition_section": "=== GIRILEN KOMPOZISYON ===",
        "report_props_inlet": "=== AKISKAN OZELLIKLERI (GIRIS PT) ===",
        "report_props_outlet": "=== AKISKAN OZELLIKLERI (CIKIS PT) ===",
        "report_selected_pipe": "=== SECILEN BORU (ASME B36.10M) ===",
        "report_performance": "=== PERFORMANS (SECILEN) ===",
        "report_alternatives": "=== ALTERNATIF SENARYOLAR ===",
        "label_inlet_pressure": "Giris Basinci",
        "label_outlet_pressure": "Cikis Basinci",
        "label_total_pressure_drop": "Toplam Basinc Kaybi",
        "label_pipe_loss": "Boru Kaybi",
        "label_fitting_loss": "Fitting Kaybi",
        "label_accel_term": "Ivmelenme Terimi",
        "label_inlet_velocity": "Giris Hizi",
        "label_outlet_velocity": "Cikis Hizi",
        "label_reynolds": "Reynolds",
        "label_friction_factor": "Surtunme Faktoru (f)",
        "label_max_length": "Maksimum Uzunluk",
        "label_pressure_bara": "bara",
        "label_pressure_bar": "bar",
        "label_velocity_ms": "m/s",
        "label_fluid_phase": "Akiskan Fazi",
        "label_vapor_quality": "Buhar Kalitesi (Q)",
        "label_formula_set": "Kullanilan Formul Seti",
        "label_two_phase_transition": "Iki Faz Gecis Mesafesi",
        "label_warning": "Uyari",
        "label_note_viscosity_fallback": "Not: Viskozite degeri fallback tahmininden alindi.",
        "label_note_thermo_fallback": "Not: Termodinamik fallback kullanildi.",
        "label_note_thermo_fallback_reason": "Not: Termodinamik fallback kullanildi ({reason}).",
        "label_max_velocity_limit": "Maksimum Hiz Limiti",
        "label_min_diameter_required": "Gerekli Min. Ic Cap (Tahmini)",
        "label_actual_flow_rate": "Gercek Akis Hizi (Giris)",
        "label_no_suitable_pipe": "UYARI: Kriterlere uygun standart boru bulunamadi!",
        "label_nominal_diameter": "Nominal Cap",
        "label_schedule": "Schedule",
        "label_outer_diameter": "Dis Cap",
        "label_wall_thickness": "Et Kalinligi",
        "label_inner_diameter": "Ic Cap",
        "label_required_wall_thickness": "Gerekli Et Kalinligi (Mukavemet)",
        "label_status": "Durum",
        "label_density": "Yogunluk",
        "label_standard_density": "Standart Yogunluk",
        "label_molecular_weight": "Molekuler Agirlik",
        "label_viscosity": "Viskozite",
        "label_compressibility": "Sikistirilabilirlik Faktoru (Z)",
        "label_cp": "Cp",
        "label_cv": "Cv",
        "label_sonic_velocity": "Ses Hizi",
        "label_error": "HATA",
        "label_message": "Mesaj",
        "unit_kg_m3": "kg/m3",
        "unit_kg_kmol": "kg/kmol",
        "unit_pa_s": "Pa.s",
        "unit_kj_kgk": "kJ/kg.K",
        "unit_mm": "mm",
        "unit_m": "m",
        "alt_unit_weight": "Birim Agirlik",
        "alt_outlet_velocity": "Cikis Hizi",
        "alt_outlet_pressure": "Cikis Basinci",
        "label_temperature": "Sicaklik",
        "no_data": "Henuz hesaplama yapilmadi.",
        "no_profile": "Bu hesaplama modu icin profil verisi bulunmuyor.",
        "status_error": "Hata",
        "dialog_gas_error_title": "Gaz Bilesimi Hatasi",
        "dialog_input_error_title": "Girdi Hatasi",
        "dialog_input_prepare_error": "Girdi verileri hazirlanamadi.",
        "dialog_calc_error_title": "Hesaplama Hatasi",
        "gas_composition_check_title": "Gaz Bilesimi Kontrolu",
        "gas_composition_warning_body": (
            "\u26a0\ufe0f GAZ BILESIMI UYARISI\n\n"
            "Girilen gaz bilesimi toplami: {total:.2f}%\n"
            "Fark: {sign}{diff:.2f}%\n\n"
            "Hesaplamaya devam etmek ister misiniz?\n\n"
            "'Evet' secerseniz:\n"
            "  \u2022 Bilesenler agirlikli ortalamalarina gore\n"
            "    %100'e normalize edilecek.\n"
            "  \u2022 Orijinal oranlar korunacak.\n\n"
            "'Hayir' secerseniz:\n"
            "  \u2022 Hesaplama iptal edilecek.\n"
            "  \u2022 Degerleri manuel duzeltebilirsiniz."
        ),
        "calc_cancelled_by_user": "Hesaplama kullanici tarafindan iptal edildi.",
        "normalization_message": "Gaz bileşimi %{total:.2f} idi, %100'e normalize edildi.",
        "log_normalization": "Gaz bileşimi normalize edildi: %{total:.2f} → %100",
        "log_calc_complete": "Hesaplama başarıyla tamamlandı.",
        "log_calc_error": "Hesaplama hatası: {error}",
        "val_mole_total_positive": "Gaz oranları toplamı pozitif olmalıdır.",
        "val_pressure_positive": "Giriş basıncı pozitif olmalıdır.",
        "val_pressure_max": "Giriş basıncı 1000 bar'dan büyük olamaz.",
        "val_temp_abs_zero": "Sıcaklık mutlak sıfırdan büyük olmalıdır.",
        "val_temp_max": "Sıcaklık 500°C'den büyük olamaz.",
        "val_flow_positive": "Akış debisi pozitif olmalıdır.",
        "val_flow_too_high": "Akış debisi çok yüksek. Lütfen değeri kontrol edin.",
        "val_length_positive": "Boru uzunluğu pozitif olmalıdır.",
        "val_diameter_positive": "Boru çapı pozitif olmalıdır.",
        "val_thickness_range": "Et kalınlığı yarıçaptan küçük olmalıdır.",
        "val_target_pressure_positive": "Hedef çıkış basıncı pozitif olmalıdır.",
        "val_max_velocity_positive": "Maksimum hız limiti pozitif olmalıdır.",
        "val_design_pressure_positive": "Tasarım basıncı pozitif olmalıdır.",
        "val_length_required_compressible": "Sıkıştırılabilir akış çap hesabı için boru uzunluğu gereklidir.",
        "val_invalid_diameter": "Geçersiz boru çapı/kalınlığı. İç çap negatif veya sıfır olamaz.",
        "val_smys_positive": "Minimum çap hesabı için SMYS (akma dayanımı) pozitif olmalıdır.",
        "val_target_pressure_below_inlet": "Hedef çıkış basıncı giriş basıncından küçük olmalıdır.",
        "val_design_factors_positive": "Tasarım faktörleri (F, E, T) pozitif olmalıdır.",
        "label_choked_status": "Sonik / Boğulma Durumu",
        "label_empirical_weymouth": "Weymouth (ΔP / P_out)",
        "label_empirical_panhandle_a": "Panhandle A (ΔP / P_out)",
        "label_empirical_panhandle_b": "Panhandle B (ΔP / P_out)",
        "config_not_found": "Yapılandırma dosyası bulunamadı: {path}",
        "update_applied_msg": "Güncelleme uygulandı. Uygulamayı yeniden başlatmanız önerilir.",
        "update_backup_label": "Yedek",
        "update_error_title": "Güncelleme Hatası",
        "schematic_target_outlet": "P_out (Hedef)",
        "schematic_pipe_dp": "ΔP boru",
        "status_ready": "Hazır",
        "status_calculating": "Hesaplanıyor...",
        "status_completed": "Tamamlandı",
        "progress_starting": "Başlatılıyor...",
        "progress_done": "Tamamlandı!",
        "report_calc_started": "Hesaplama başlatıldı...\n",
        "results_view_3d": "🧊 3D Görünüm",
        "view3d_title": "3D Boru Hattı Profili",
        "view3d_color_by": "Renklendirme:",
        "view3d_metric_pressure": "Basınç (bar)",
        "view3d_metric_velocity": "Hız (m/s)",
        "view3d_cam_iso": "İzometrik",
        "view3d_cam_side": "Yandan",
        "view3d_cam_top": "Üstten",
        "view3d_no_data": "3D görünüm için önce bir hesaplama çalıştırın.",
        "view3d_distance_axis": "Mesafe (m)",
        "view3d_radial_axis": "Yarıçap (mm)",
        "view3d_inlet": "GİRİŞ",
        "view3d_outlet": "ÇIKIŞ",
        "pipe_custom_nps": "Manuel / Özel",
        "footer_engineering_tools": "Mühendislik Araçları",
        "warning_pressure_clamped": "Hat basıncı minimum sınıra (1000 Pa / 0.01 bar) ulaştı; sonuç sınırlandırılmış profil üzerinden raporlandı.",
        "warning_length_clamped": "Maksimum uzunluk arama üst sınırına (1.000.000 m) ulaştı; daha uzun hat gerekebilir.",
        "dialog_ok": "Tamam",
        "val_thickness_positive": "Et kalınlığı pozitif olmalıdır.",
        "phase_warn_liquid": "Sıvı faz tespit edildi! Sıvı Darcy-Weisbach formülasyonu aktif.",
        "phase_warn_two_phase": "İki fazlı akış (gaz + sıvı) tespit edildi! Lockhart-Martinelli kayıp hesabı aktif.",
        "phase_warn_two_phase_envelope": "İki fazlı akış tespit edildi (faz zarfı yaklaşımı); Lockhart-Martinelli hesabı aktif.",
        "phase_warn_pt_unsolved": "CoolProp PT flash bu noktada çözülemedi; akışkan fazı tam belirlenemedi.",
        "phase_warn_unknown": "Akışkan fazı net olarak belirlenemedi.",
        "choked_status_mach_warn": "Uyarı (Mach > 0.8)",
        "choked_status_ok": "Uygun",
        "update_frozen_zip_blocked": "Paketlenmiş sürümde kaynak ZIP güncellemesi uygulanamaz. Lütfen indirilen .exe veya .dmg kurulum dosyasını çalıştırın.",
        "theme_switched_log": "Tema '{theme}' olarak değiştirildi.",
        "phase_label_gas": "Gaz",
        "phase_label_liquid": "Sıvı",
        "phase_label_twophase": "İki Fazlı (Gaz + Sıvı)",
        "phase_label_supercritical": "Süperkritik",
        "phase_label_unknown": "Bilinmiyor",
        "formula_label_darcy": "Darcy-Weisbach",
        "formula_label_lockhart": "Lockhart-Martinelli",
        "formula_label_panhandle_a": "Panhandle A",
        "formula_label_panhandle_b": "Panhandle B",
        "formula_label_weymouth": "Weymouth",
        "formula_label_aga": "AGA",
        "vel_status_ok": "Limit Dahilinde ✓",
        "vel_status_exceeded": "LİMİT AŞILDI ⚠",
        "alt_thicker": "Daha Kalın",
        "alt_thinner_ok": "Daha İnce (Limit İçi)",
        "alt_thinner_exceeded": "Daha İnce (Hız Limiti Aşılır)",
        "alt_lowest_weight": "En Düşük Ağırlık",
        "choked_status_sonic": "Sonik / Boğulmuş Akış (Ma ≥ 1)",
        "choked_status_subsonic": "Subsonik (Ma = {mach:.2f})",
        "err_file_too_large": "Proje dosyası izin verilen maksimum boyutu (10 MB) aşıyor.",
        "err_invalid_project_format": "Geçersiz proje dosyası biçimi.",
        "report_empty_warning": "Rapor oluşturulacak geçerli hesaplama verisi bulunamadı.",
        "formula_label_two_phase": "Lockhart-Martinelli (İki Fazlı Korelasyon)",
        "formula_label_single_phase_liquid": "Darcy-Weisbach + Churchill f + İvmelenme Düzeltmesi",
        "formula_label_single_phase_incompressible_gas": "Darcy-Weisbach (Sıkıştırılamaz Gaz)",
        "formula_label_single_phase_gas": "Darcy-Weisbach (Sıkıştırılabilir Gaz)",
        "unit_kg_per_m": "kg/m",
        "unit_m3_s": "m³/s",
        "choked_status_choked": "Boğulmuş Akış (Ma ≥ 1)",
        "profile_length_mismatch": "Profil dizi uzunlukları uyumsuz; yalnızca ortak uzunluk aktarıldı.",
        "session_restored_log": "Dil değişikliği sonrası oturum geri yüklendi.",
    },
    
    "en": {
        # App Title
        "app_title": "Natural Gas Calculator",
        
        # Menu - File
        "menu_file": "File",
        "menu_save_project": "Save Project (JSON)",
        "menu_load_project": "Open Project (JSON)",
        "menu_exit": "Exit",
        
        # Menu - Update
        "menu_update": "Update",
        "menu_check_updates": "Check for Updates",
        "menu_download_latest": "Download Latest Version",
        "menu_apply_update": "Apply Update from Zip...",
        "menu_update_config": "Update Configuration...",
        
        # Menu - Language
        "menu_language": "Language",
        "lang_turkish": "Türkçe",
        "lang_english": "English",
        "menu_view": "View",
        "theme_light": "Light Theme",
        "theme_dark": "Dark Theme",
        "theme_contrast": "High Contrast",
        
        # Tabs
        "tab_calculation": "Calculation",
        "tab_logs": "Activity Log",
        
        # Sections
        "section_gas_mixture": "1. Gas Mixture",
        "section_process_conditions": "2. Process Conditions",
        "section_pipe_properties": "3. Pipe and Line Properties",
        "section_design_criteria": "Design Criteria (Min. Diameter Calc.)",
        "section_fittings": "Pipe Fittings (Count)",
        "toggle_fittings_show": "▶ Show Pipe Fittings",
        "toggle_fittings_hide": "▼ Hide Pipe Fittings",
        
        # Gas Section
        "gas_search": "Search Gas:",
        "btn_add_gas": "Add",
        "gas_total": "Total:",
        "composition_type": "Composition Type:",
        "mol_percent": "Mol %",
        "mass_percent": "Mass %",
        "gas_preset": "Preset:",
        "gas_preset_select": "-- Select --",
        
        # Process Section
        "inlet_pressure": "Inlet Pressure:",
        "temperature": "Temperature:",
        "flow_rate": "Flow Rate:",
        "calc_target": "Calculation Target:",
        "thermo_model": "Model:",
        "flow_type": "Flow Type:",
        
        # Calculation Targets
        "target_pressure_drop": "Outlet Pressure",
        "target_max_length": "Maximum Length",
        "target_min_diameter": "Minimum Diameter",
        
        # Flow Types
        "flow_incompressible": "Incompressible",
        "flow_compressible": "Compressible",
        
        # Pipe Section
        "material": "Material:",
        "length": "Length (m):",
        "outer_diameter": "Outer Diameter (mm):",
        "wall_thickness": "Wall Thickness (mm):",
        "nps": "NPS:",
        "schedule": "Schedule:",
        "smys": "SMYS (MPa):",
        "target_outlet_pressure": "Target Outlet Pressure:",
        "max_velocity": "Max. Velocity (m/s):",
        "design_pressure": "Design Pressure:",
        "factor_f": "Design Factor (F):",
        "factor_e": "Longit. Joint Factor (E):",
        "factor_t": "Temp. Derating Factor (T):",
        "unit_weight": "Unit Weight (API 5L):",
        "label_selected_pipe": "Selected Pipe",
        "label_limit_velocity": "Limit Velocity",
        "label_alternative_options": "Alternative Options",
        "label_no_pipe_found": "No Suitable Pipe",
        "label_mass_flow": "Mass Flow",
        "opt_lowest_weight": "Optimize for Lowest Weight",
        "fast_calc": "Fast Calculation (Skip Large)",
        
        # Results Section
        "results_summary": "Summary Table",
        "results_schematic": "System Schematic",
        "results_report": "Detailed Report",
        
        # Buttons
        "btn_calculate": "CALCULATE",
        
        # Schematic Labels
        "schematic_inlet": "INLET",
        "schematic_outlet": "OUTLET",
        "schematic_pending": "Calculation Pending",
        "schematic_calculating": "Calculating...",
        "schematic_completed": "Calculation Completed",
        "schematic_error": "Calculation Error",
        
        # Log Section
        "log_filter": "Filter:",
        "log_all": "All",
        "log_info": "INFO",
        "log_error": "ERROR",
        "btn_clear_logs": "Clear",
        
        # Messages
        "msg_program_started": "PROGRAM STARTED",
        "msg_version": "Application version",
        
        # Validation
        "validation_add_gas": "You must add at least one gas component.",
        
        # Gas Composition
        "gas_composition_warning": "Gas composition total is",
        
        # Updates
        "update_checking": "Checking for updates...",
        "update_config_error": "Update configuration missing or connection error.",
        "update_new_version": "New version found",
        "update_changes": "Changes",
        "update_download_ask": "Do you want to download?",
        "update_available": "Update Available",
        "update_up_to_date": "Your application is up to date.",
        "update_downloading": "Downloading latest version...",
        "update_downloaded": "File downloaded",
        "update_download_cancelled": "Update download was cancelled.",
        "update_private_repo_skip": "Automatic update check was skipped. A GitHub token is required for the private repository.",
        "update_apply_ask": "Do you want to apply the update now?",
        "update_later": "You can apply it later from 'Apply Update from Zip...' menu.",
        "update_no_asset": "No downloadable asset found.",
        "update_exe_ready": "The downloaded file is a .exe update package. Close the current program and run the downloaded file to complete the update.",
        "update_open_folder_ask": "Open the folder that contains the downloaded file?",
        
        # Dialogs
        "dialog_update": "Update",
        "dialog_info": "Info",
        "dialog_error": "Error",
        
        # Tooltips
        "tooltip_factor_f": "Design Factor (F)\nPer ASME B31.8:\n0.72 (Class 1)\n0.60 (Class 2)\n0.50 (Class 3)\n0.40 (Class 4)",
        "tooltip_factor_e": "Longitudinal Joint Factor (E)\n1.00 (Seamless/ERW)\n0.80 (Some spiral welded types)",
        "tooltip_factor_t": "Temperature Derating Factor (T)\n1.00 (<= 250°F)\n0.967 (275°F)\n0.933 (300°F)",
        
        # Language Change
        "lang_change_title": "Language Change",
        "lang_change_message": "The application needs to restart to change the language.",
        "lang_restart_now": "Restart now?",
        
        # Log Headers
        "log_time": "Time",
        "log_level": "Level",
        "log_message": "Message",
        
        # Report
        "report_saved": "Report saved.",
        "dialog_success": "Success",
        
        # Gas selection
        "select_gas": "Select Gas",
        "delete": "Delete",
        
        # Results table
        "result_parameter": "Parameter",
        "result_value": "Value",
        "result_unit": "Unit",
        "results_profile_data": "Profile Data",
        "results_charts": "Charts",
        "export_csv": "Export to CSV",
        "col_distance": "Distance (m)",
        "col_pressure": "Pressure (Pa)",
        "col_velocity": "Velocity (m/s)",
        "warning_choked": "WARNING: Flow is very close to or exceeding sonic velocity (Mach > 0.8)! Consider increasing pipe diameter.",
        
        # Project
        "project_saved": "Project saved.",
        "project_loaded": "Project loaded.",
        "save_error": "Save error",
        "load_error": "Load error",
        
        # Results panel
        "calculation_results": "Calculation Results",
        "calculating_progress": "Calculating... {pct}%",
        "show_graphs": "Show Graphs",
        "save_report": "Save Report",
        
        # Advanced Mode
        "menu_advanced_mode": "🔬 Advanced Mode (Empirical / Erosion / Heat)",
        
        # Empirical / Erosion
        "label_erosion_velocity": "Erosion Velocity Limit (API RP 14E)",
        "label_actual_velocity": "Actual Velocity",
        "label_empirical_comparison": "Empirical Model Comparison",
        
        # Menu - Help
        "menu_help": "Help",
        "menu_user_settings": "User Settings...",
        "menu_user_guide": "User Guide",
        "menu_about": "About",
        
        # About Dialog
        "about_title": "About",
        "about_description": "A calculation tool for gas flow, pressure drop and pipe strength analysis according to engineering standards.",
        "dont_show_again": "Do not show again",
        
        # User Guide
        "guide_title": "User Guide",
        "guide_content": """USER GUIDE
=================

This program performs gas flow, pressure drop, and pipe strength calculations according to engineering standards.

1.  GAS MIXTURE:
    • Select components and enter percentages
    • Use Live Search to easily filter the gas list
    • Choose Composition Type (Mol % / Mass %)

2.  INPUT CONDITIONS:
    • Select Inlet Pressure, Temperature and their units

3.  FLOW AND DESIGN CRITERIA:
    • Enter Flow Rate and Max. Velocity limit
    • Specify Design Pressure, Material and ASME B31.8 design factors (F, E, T)
    • This data is critical for pipe strength verification

4.  CALCULATION OPTIONS:
    • Fluid Property: Choose whether to ignore density changes along 
      the pipe. For long pipelines, "Compressible" should be selected.
    • Thermodynamic Model: Select the mathematical model for calculating 
      gas properties (e.g., Peng-Robinson or CoolProp).
    • Calculation Target:
        - Outlet Pressure: Calculates outlet pressure for a given length.
        - Maximum Length: Calculates maximum pipe length between inlet 
          and target outlet pressure.
        - Minimum Diameter: Selects the lightest commercial pipe based 
          on velocity limit and design pressure (ASME B36.10M list).

5.  PIPE GEOMETRY AND FITTINGS:
    • Diameter / Wall Thickness: Used only in "Outlet Pressure" and 
      "Maximum Length" modes.
    • Pipe Fittings: Enter quantities for valves and elbows to calculate 
      local losses from equipment in the pipeline.
    • Kv/Cv inputs: Enable more precise K-factor calculation for 
      ball valves.

6.  ACTIVITY LOG TAB:
    • All iterations, critical decisions and errors can be tracked 
      in this tab with timestamps.
    • Use filter options to display only specific levels.

NOTES:
• Decimal number input with comma and dot is supported.
• Calculation progress can be tracked during execution.
• Results can be viewed in table, schematic and detailed report formats.
• Save/load projects to preserve your work.
""",
        
        # Schematic
        "schematic_title_pd": "Pressure Drop Analysis",
        "schematic_title_ml": "Maximum Length Analysis",
        "schematic_title_md": "Minimum Diameter Selection",
        "schematic_weight": "Weight",
        "schematic_limit": "limit",
        "schematic_laminar": "Laminar",
        "schematic_transitional": "Transitional",
        "schematic_turbulent": "Turbulent",
        "schematic_pipe_wt": "wt",
        "schematic_fitting": "Fitting",
        
        # Real-time Validation
        "val_invalid_format": "Invalid number format",
        "val_min_value": "Minimum value",
        "val_max_value": "Maximum value",
        "val_no_zero": "Value cannot be zero",
        "val_no_negative": "Value cannot be negative",
        
        # Charts
        "chart_distance": "Distance (m)",
        "chart_pressure": "Pressure (bar)",
        "chart_velocity": "Velocity (m/s)",
        "chart_pressure_profile": "Pressure Profile Along the Line",
        "chart_velocity_profile": "Velocity Profile Along the Line",
        
        # Program Details
        "program_details_title": "Program Details and References",
        "program_details_content": """PROGRAM DETAILS AND REFERENCES
==============================

This program is designed to reflect your expertise in Gas Compressors, Pumps, Turbomachinery, and Fluid Mechanics.

FUNDAMENTAL PRINCIPLES USED:

1.  FLOW ANALYSIS:
    • Velocity Criterion: Minimum required inner diameter is calculated for 
      velocity control:
        A_min = Q_act / v_max
    • Friction Factor (f): Iterative solution of the Colebrook-White 
      correlation for the Darcy-Weisbach equation.
    • Pressure Loss (ΔP): Darcy-Weisbach equation and local loss coefficients (ΣK):
        ΔP_total = f × (L/D_i) × (ρ×v²/2) + ΣK × (ρ×v²/2)
    • Compressible Flow: Iterative solution of average conditions under 
      isothermal flow assumption.

2.  THERMODYNAMIC MODELS (Z, ρ, Cp, μ Calculations):
    • CoolProp (High Accuracy): Thermodynamic property calculations based on 
      Helmholtz Free Energy equations with the highest accuracy level. 
      Critical point errors in viscosity calculations are safely handled 
      using Lee-Kesler/LBC correlation fallback estimates.
    • Peng-Robinson (PR EOS): The standard Cubic Equation of State for phase 
      equilibrium and density calculations in the hydrocarbon processing industry.
    • Soave-Redlich-Kwong (SRK EOS): Another commonly used Cubic Equation of 
      State as an alternative to PR.
    • Pseudo-Critical (Kay's Rule): A fast engineering estimation model that 
      determines the pseudo-critical points of the mixture and estimates the 
      Z factor using Standing-Katz chart correlations.

3.  PIPE STRENGTH AND SELECTION:
    • Wall Thickness (ASME B31.8 - Gas Transmission): 
      Required minimum wall thickness (for Hoop Stress):
        t_required = (P_design × D_o) / (2 × SMYS × F × E × T)
      
      P_design: Design Pressure (Gauge)
      D_o: Outer Diameter
      SMYS: Specified Minimum Yield Strength
      F, E, T: ASME B31.8 design factors
      
    • Commercial Pipe Selection: All commercial NPS and Schedules listed per 
      ASME B36.10M-2018 standard are evaluated, and the smallest pipe meeting 
      both velocity and strength criteria is selected.

REFERENCES:
• ASME B31.8 (Gas Transmission and Distribution Piping Systems)
• ASME B36.10M (Welded and Seamless Wrought Steel Pipe)
• CoolProp Documentation (EOS implementations for fluid properties)
• Peng, D.-Y.; Robinson, D. B. (1976). Ind. Eng. Chem. Fundam., 15(1), 59-64.
• Soave, G. (1972). Chem. Eng. Sci., 27(6), 1197-1203.
        • Kay, W.B. (1936). Ind. Eng. Chem., 28(9), 1014-1019.
""",

        ################################
        # Report Sections
        ################################
        "report_title": "=== CALCULATION RESULT ===",
        "report_target_pressure_drop": "Target: Outlet Pressure",
        "report_target_max_length": "Target: Maximum Length",
        "report_target_min_diameter": "Target: Minimum Diameter Selection",
        "report_phase_section": "=== PHASE STATUS ===",
        "report_phase_section_warn": "=== PHASE STATUS [WARNING] ===",
        "report_composition_section": "=== INPUT COMPOSITION ===",
        "report_props_inlet": "=== FLUID PROPERTIES (INLET PT) ===",
        "report_props_outlet": "=== FLUID PROPERTIES (OUTLET PT) ===",
        "report_selected_pipe": "=== SELECTED PIPE (ASME B36.10M) ===",
        "report_performance": "=== PERFORMANCE (SELECTED) ===",
        "report_alternatives": "=== ALTERNATIVE SCENARIOS ===",
        "label_inlet_pressure": "Inlet Pressure",
        "label_outlet_pressure": "Outlet Pressure",
        "label_total_pressure_drop": "Total Pressure Drop",
        "label_pipe_loss": "Pipe Loss",
        "label_fitting_loss": "Fitting Loss",
        "label_accel_term": "Acceleration Term",
        "label_inlet_velocity": "Inlet Velocity",
        "label_outlet_velocity": "Outlet Velocity",
        "label_reynolds": "Reynolds",
        "label_friction_factor": "Friction Factor (f)",
        "label_max_length": "Maximum Length",
        "label_pressure_bara": "bara",
        "label_pressure_bar": "bar",
        "label_velocity_ms": "m/s",
        "label_fluid_phase": "Fluid Phase",
        "label_vapor_quality": "Vapor Quality (Q)",
        "label_formula_set": "Formula Set Used",
        "label_two_phase_transition": "Two-Phase Transition Distance",
        "label_warning": "Warning",
        "label_note_viscosity_fallback": "Note: Viscosity value from fallback estimation.",
        "label_note_thermo_fallback": "Note: Thermodynamic fallback used.",
        "label_note_thermo_fallback_reason": "Note: Thermodynamic fallback used ({reason}).",
        "label_max_velocity_limit": "Max Velocity Limit",
        "label_min_diameter_required": "Required Min. Inner Diameter (Estimated)",
        "label_actual_flow_rate": "Actual Flow Rate (Inlet)",
        "label_no_suitable_pipe": "WARNING: No suitable standard pipe found!",
        "label_nominal_diameter": "Nominal Diameter",
        "label_schedule": "Schedule",
        "label_outer_diameter": "Outer Diameter",
        "label_wall_thickness": "Wall Thickness",
        "label_inner_diameter": "Inner Diameter",
        "label_required_wall_thickness": "Required Wall Thickness (Strength)",
        "label_status": "Status",
        "label_density": "Density",
        "label_standard_density": "Standard Density",
        "label_molecular_weight": "Molecular Weight",
        "label_viscosity": "Viscosity",
        "label_compressibility": "Compressibility Factor (Z)",
        "label_cp": "Cp",
        "label_cv": "Cv",
        "label_sonic_velocity": "Sonic Velocity",
        "label_error": "ERROR",
        "label_message": "Message",
        "unit_kg_m3": "kg/m\u00b3",
        "unit_kg_kmol": "kg/kmol",
        "unit_pa_s": "Pa\u00b7s",
        "unit_kj_kgk": "kJ/kg\u00b7K",
        "unit_mm": "mm",
        "unit_m": "m",
        "alt_unit_weight": "Unit Weight",
        "alt_outlet_velocity": "Outlet Velocity",
        "alt_outlet_pressure": "Outlet Pressure",
        "label_temperature": "Temperature",
        "no_data": "No calculation has been run yet.",
        "no_profile": "No profile data is available for this calculation mode.",
        "status_error": "Error",
        "dialog_gas_error_title": "Gas Composition Error",
        "dialog_input_error_title": "Input Error",
        "dialog_input_prepare_error": "Could not prepare input parameters.",
        "dialog_calc_error_title": "Calculation Error",
        "gas_composition_check_title": "Gas Composition Check",
        "gas_composition_warning_body": (
            "\u26a0\ufe0f GAS COMPOSITION WARNING\n\n"
            "Entered gas composition total: {total:.2f}%\n"
            "Difference: {sign}{diff:.2f}%\n\n"
            "Do you want to continue with the calculation?\n\n"
            "If you select 'Yes':\n"
            "  \u2022 Components will be normalized to 100%\n"
            "    proportionally.\n"
            "  \u2022 Original ratios will be preserved.\n\n"
            "If you select 'No':\n"
            "  \u2022 Calculation will be cancelled.\n"
            "  \u2022 You can edit the values manually."
        ),
        "calc_cancelled_by_user": "Calculation cancelled by user.",
        "normalization_message": "Gas composition was {total:.2f}%, normalized to 100%.",
        "log_normalization": "Gas composition normalized: {total:.2f}% -> 100%",
        "log_calc_complete": "Calculation completed successfully.",
        "log_calc_error": "Calculation error: {error}",
        "val_mole_total_positive": "Gas composition total must be positive.",
        "val_pressure_positive": "Inlet pressure must be positive.",
        "val_pressure_max": "Inlet pressure cannot exceed 1000 bar.",
        "val_temp_abs_zero": "Temperature must be above absolute zero.",
        "val_temp_max": "Temperature cannot exceed 500\u00b0C.",
        "val_flow_positive": "Flow rate must be positive.",
        "val_flow_too_high": "Flow rate is too high. Please check the value.",
        "val_length_positive": "Pipe length must be positive.",
        "val_diameter_positive": "Pipe diameter must be positive.",
        "val_thickness_range": "Wall thickness must be less than pipe radius.",
        "val_target_pressure_positive": "Target outlet pressure must be positive.",
        "val_max_velocity_positive": "Maximum velocity limit must be positive.",
        "val_design_pressure_positive": "Design pressure must be positive.",
        "val_length_required_compressible": "Pipe length is required for compressible diameter sizing.",
        "val_invalid_diameter": "Invalid pipe diameter/thickness. Inner diameter must be positive.",
        "val_smys_positive": "SMYS (yield strength) must be positive for minimum diameter sizing.",
        "val_target_pressure_below_inlet": "Target outlet pressure must be less than inlet pressure.",
        "val_design_factors_positive": "Design factors (F, E, T) must be positive.",
        "label_choked_status": "Sonic / Choked Status",
        "label_empirical_weymouth": "Weymouth (ΔP / P_out)",
        "label_empirical_panhandle_a": "Panhandle A (ΔP / P_out)",
        "label_empirical_panhandle_b": "Panhandle B (ΔP / P_out)",
        "config_not_found": "Configuration file not found: {path}",
        "update_applied_msg": "Update applied. Restarting the application is recommended.",
        "update_backup_label": "Backup",
        "update_error_title": "Update Error",
        "schematic_target_outlet": "P_out (Target)",
        "schematic_pipe_dp": "ΔP pipe",
        "status_ready": "Ready",
        "status_calculating": "Calculating...",
        "status_completed": "Completed",
        "progress_starting": "Starting...",
        "progress_done": "Done!",
        "report_calc_started": "Calculation started...\n",
        "results_view_3d": "🧊 3D View",
        "view3d_title": "3D Pipeline Profile",
        "view3d_color_by": "Color by:",
        "view3d_metric_pressure": "Pressure (bar)",
        "view3d_metric_velocity": "Velocity (m/s)",
        "view3d_cam_iso": "Isometric",
        "view3d_cam_side": "Side",
        "view3d_cam_top": "Top",
        "view3d_no_data": "Run a calculation first to view the 3D pipeline.",
        "view3d_distance_axis": "Distance (m)",
        "view3d_radial_axis": "Radius Offset (mm)",
        "view3d_inlet": "INLET",
        "view3d_outlet": "OUTLET",
        "pipe_custom_nps": "Manual / Custom",
        "footer_engineering_tools": "Engineering Tools",
        "warning_pressure_clamped": "Line pressure reached the minimum limit (1000 Pa / 0.01 bar); result reported over a clamped profile.",
        "warning_length_clamped": "Maximum length reached the search upper limit (1,000,000 m); required length may be larger.",
        "dialog_ok": "OK",
        "val_thickness_positive": "Wall thickness must be positive.",
        "phase_warn_liquid": "Liquid phase detected! Liquid Darcy-Weisbach formulation active.",
        "phase_warn_two_phase": "Two-phase flow (gas + liquid) detected! Lockhart-Martinelli loss model active.",
        "phase_warn_two_phase_envelope": "Two-phase flow detected (phase envelope approximation); Lockhart-Martinelli model active.",
        "phase_warn_pt_unsolved": "CoolProp PT flash did not converge at this point; fluid phase uncertain.",
        "phase_warn_unknown": "Fluid phase could not be determined clearly.",
        "choked_status_mach_warn": "Warning (Mach > 0.8)",
        "choked_status_ok": "OK",
        "update_frozen_zip_blocked": "Source ZIP updates cannot be applied to a packaged executable. Please run the downloaded .exe or .dmg installer.",
        "theme_switched_log": "Theme switched to '{theme}'.",
        "phase_label_gas": "Gas",
        "phase_label_liquid": "Liquid",
        "phase_label_twophase": "Two-Phase (Gas + Liquid)",
        "phase_label_supercritical": "Supercritical",
        "phase_label_unknown": "Unknown",
        "formula_label_darcy": "Darcy-Weisbach",
        "formula_label_lockhart": "Lockhart-Martinelli",
        "formula_label_panhandle_a": "Panhandle A",
        "formula_label_panhandle_b": "Panhandle B",
        "formula_label_weymouth": "Weymouth",
        "formula_label_aga": "AGA",
        "vel_status_ok": "Within Limit ✓",
        "vel_status_exceeded": "LIMIT EXCEEDED ⚠",
        "alt_thicker": "Thicker",
        "alt_thinner_ok": "Thinner (Within Limit)",
        "alt_thinner_exceeded": "Thinner (Exceeds Velocity Limit)",
        "alt_lowest_weight": "Lowest Weight",
        "choked_status_sonic": "Sonic / Choked Flow (Ma ≥ 1)",
        "choked_status_subsonic": "Subsonic (Ma = {mach:.2f})",
        "err_file_too_large": "Project file exceeds maximum allowed size (10 MB).",
        "err_invalid_project_format": "Invalid project file format.",
        "report_empty_warning": "No valid calculation data found to generate a report.",
        "formula_label_two_phase": "Lockhart-Martinelli (Two-Phase Correlation)",
        "formula_label_single_phase_liquid": "Darcy-Weisbach + Churchill f + Acceleration Correction",
        "formula_label_single_phase_incompressible_gas": "Darcy-Weisbach (Incompressible Gas)",
        "formula_label_single_phase_gas": "Darcy-Weisbach (Compressible Gas)",
        "unit_kg_per_m": "kg/m",
        "unit_m3_s": "m³/s",
        "choked_status_choked": "Choked Flow (Ma ≥ 1)",
        "profile_length_mismatch": "Profile array lengths differ; exported common prefix only.",
        "session_restored_log": "Session restored after language change.",
    }
}

# Fitting names translations
FITTING_TRANSLATIONS = {
    "tr": {
        "90° Dirsek": "90° Dirsek",
        "45° Dirsek": "45° Dirsek",
        "30° Dirsek": "30° Dirsek",
        "60° Dirsek": "60° Dirsek",
        "180° Dirsek": "180° Dirsek",
        "Tee (Doğrudan)": "Tee (Doğrudan)",
        "Tee (Yan Dal)": "Tee (Yan Dal)",
        "Küresel Vana (Tam Açık)": "Küresel Vana (Tam Açık)",
        "Globe Vana (Tam Açık)": "Globe Vana (Tam Açık)",
        "Gate Vana (Tam Açık)": "Gate Vana (Tam Açık)",
        "Check Valve": "Check Valve",
    },
    "en": {
        "90° Dirsek": "90° Elbow",
        "45° Dirsek": "45° Elbow",
        "30° Dirsek": "30° Elbow",
        "60° Dirsek": "60° Elbow",
        "180° Dirsek": "180° U-Bend",
        "Tee (Doğrudan)": "Tee (Run)",
        "Tee (Yan Dal)": "Tee (Branch)",
        "Küresel Vana (Tam Açık)": "Ball Valve (Fully Open)",
        "Globe Vana (Tam Açık)": "Globe Valve (Fully Open)",
        "Gate Vana (Tam Açık)": "Gate Valve (Fully Open)",
        "Check Valve": "Check Valve",
    }
}


def set_language(lang: str):
    """Set the current language."""
    global _current_lang
    if lang in TRANSLATIONS:
        _current_lang = lang


def get_language() -> str:
    """Get the current language code."""
    return _current_lang


def t(key: str, default: str = None) -> str:
    """Get translation for a key."""
    translations = TRANSLATIONS.get(_current_lang, TRANSLATIONS["tr"])
    return translations.get(key, default or key)


def t_fitting(fitting_name: str) -> str:
    """Get translated fitting name."""
    translations = FITTING_TRANSLATIONS.get(_current_lang, FITTING_TRANSLATIONS["tr"])
    return translations.get(fitting_name, fitting_name)


def get_fitting_name_tr(fitting_name_translated: str) -> str:
    """Get Turkish fitting name from translated name (for K factor lookup)."""
    if _current_lang == "tr":
        return fitting_name_translated
    # Reverse lookup
    en_to_tr = {v: k for k, v in FITTING_TRANSLATIONS["en"].items()}
    return en_to_tr.get(fitting_name_translated, fitting_name_translated)
