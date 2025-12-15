import { createContext, useContext, useState } from 'react';

const translations = {
    en: {
        // Menu
        dashboard: 'Dashboard',
        upload: 'Upload Policies',
        compare: 'Compare Policies',
        chat: 'Chat ARCA',
        agents: 'Agents',
        settings: 'Settings',
        logout: 'Logout',

        // Common
        search: 'Search policies, reports...',
        loading: 'Loading...',
        error: 'Error',
        success: 'Success',
        cancel: 'Cancel',
        save: 'Save',
        delete: 'Delete',
        edit: 'Edit',

        // Upload Page
        uploadTitle: 'Upload Policies',
        uploadSubtitle: 'Upload your company documents for AI analysis.',
        clickToUpload: 'Click to upload or drag and drop',
        fileTypes: 'PDF, DOCX, TXT (Max 10MB)',
        selectFiles: 'Select Files',
        recentUploads: 'Recent Uploads',
        uploadSuccess: 'File uploaded successfully!',

        // Agents Page
        agentsTitle: 'Agent Workflow Testing',
        uploadDocuments: 'Upload Documents',
        uploadFile: 'Upload File',
        executeWorkflow: 'Execute Agent Workflow',
        runAgents: 'Run Agents',
        executionStatus: 'Execution Status',
        finalReport: 'Final Report',

        // Chat Page
        chatTitle: 'ARCA Compliance Assistant',
        chatPlaceholder: 'Type your compliance question...',
        online: 'Online',
        aiPowered: 'AI-Powered',

        // Status
        idle: 'Idle',
        processing: 'Processing...',
        completed: 'Loaded',
        starting: 'Starting...',
        running: 'Running...',
        failed: 'Error'
    },
    fr: {
        // Menu
        dashboard: 'Tableau de bord',
        upload: 'Télécharger des politiques',
        compare: 'Comparer les politiques',
        chat: 'Chat ARCA',
        agents: 'Agents',
        settings: 'Paramètres',
        logout: 'Déconnexion',

        // Common
        search: 'Rechercher des politiques, rapports...',
        loading: 'Chargement...',
        error: 'Erreur',
        success: 'Succès',
        cancel: 'Annuler',
        save: 'Enregistrer',
        delete: 'Supprimer',
        edit: 'Modifier',

        // Upload Page
        uploadTitle: 'Télécharger des politiques',
        uploadSubtitle: 'Téléchargez vos documents d\'entreprise pour l\'analyse IA.',
        clickToUpload: 'Cliquez pour télécharger ou glissez-déposez',
        fileTypes: 'PDF, DOCX, TXT (Max 10MB)',
        selectFiles: 'Sélectionner des fichiers',
        recentUploads: 'Téléchargements récents',
        uploadSuccess: 'Fichier téléchargé avec succès!',

        // Agents Page
        agentsTitle: 'Test du flux de travail des agents',
        uploadDocuments: 'Télécharger des documents',
        uploadFile: 'Télécharger le fichier',
        executeWorkflow: 'Exécuter le flux de travail',
        runAgents: 'Exécuter les agents',
        executionStatus: 'Statut d\'exécution',
        finalReport: 'Rapport final',

        // Chat Page
        chatTitle: 'Assistant de conformité ARCA',
        chatPlaceholder: 'Tapez votre question de conformité...',
        online: 'En ligne',
        aiPowered: 'Alimenté par IA',

        // Status
        idle: 'Inactif',
        processing: 'Traitement...',
        completed: 'Chargé',
        starting: 'Démarrage...',
        running: 'En cours...',
        failed: 'Erreur'
    },
    ar: {
        // Menu
        dashboard: 'لوحة التحكم',
        upload: 'تحميل السياسات',
        compare: 'مقارنة السياسات',
        chat: 'دردشة ARCA',
        agents: 'الوكلاء',
        settings: 'الإعدادات',
        logout: 'تسجيل الخروج',

        // Common
        search: 'البحث عن السياسات والتقارير...',
        loading: 'جاري التحميل...',
        error: 'خطأ',
        success: 'نجح',
        cancel: 'إلغاء',
        save: 'حفظ',
        delete: 'حذف',
        edit: 'تعديل',

        // Upload Page
        uploadTitle: 'تحميل السياسات',
        uploadSubtitle: 'قم بتحميل مستندات شركتك لتحليل الذكاء الاصطناعي.',
        clickToUpload: 'انقر للتحميل أو اسحب وأفلت',
        fileTypes: 'PDF, DOCX, TXT (الحد الأقصى 10 ميجابايت)',
        selectFiles: 'اختر الملفات',
        recentUploads: 'التحميلات الأخيرة',
        uploadSuccess: 'تم تحميل الملف بنجاح!',

        // Agents Page
        agentsTitle: 'اختبار سير عمل الوكلاء',
        uploadDocuments: 'تحميل المستندات',
        uploadFile: 'تحميل الملف',
        executeWorkflow: 'تنفيذ سير العمل',
        runAgents: 'تشغيل الوكلاء',
        executionStatus: 'حالة التنفيذ',
        finalReport: 'التقرير النهائي',

        // Chat Page
        chatTitle: 'مساعد الامتثال ARCA',
        chatPlaceholder: 'اكتب سؤال الامتثال الخاص بك...',
        online: 'متصل',
        aiPowered: 'مدعوم بالذكاء الاصطناعي',

        // Status
        idle: 'خامل',
        processing: 'جاري المعالجة...',
        completed: 'تم التحميل',
        starting: 'جاري البدء...',
        running: 'قيد التشغيل...',
        failed: 'خطأ'
    }
};

const LanguageContext = createContext();

export const LanguageProvider = ({ children }) => {
    const [language, setLanguage] = useState('en');

    const t = (key) => translations[language][key] || key;

    return (
        <LanguageContext.Provider value={{ language, setLanguage, t }}>
            {children}
        </LanguageContext.Provider>
    );
};

export const useLanguage = () => {
    const context = useContext(LanguageContext);
    if (!context) {
        throw new Error('useLanguage must be used within LanguageProvider');
    }
    return context;
};
