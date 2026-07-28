import { useLanguageStore } from '../store/language'

export const translations = {
  nav: {
    practice: { ar: 'تمرين', en: 'Practice' },
    statdna: { ar: 'StatDNA', en: 'StatDNA' },
    signIn: { ar: 'تسجيل الدخول', en: 'Sign In' },
  },
  home: {
    badge: { ar: 'تمارين إحصاء مدعومة بالذكاء الاصطناعي', en: 'AI-Powered Statistics Practice' },
    titleStart: { ar: 'أتقن الإحصاء مع', en: 'Master Statistics with' },
    titleHighlight: { ar: 'مسائل لا نهائية', en: 'Infinite Problems' },
    subtitle: {
      ar: 'الـ StatDNA بتاعك بيتطور مع كل مسألة. الذكاء الاصطناعي بيولّد تحديات مخصصة تتكيف مع نقاط قوتك وتستهدف نقاط ضعفك.',
      en: 'Your StatDNA evolves with every problem. Our AI generates personalized challenges that adapt to your strengths and target your weaknesses.',
    },
    forYou: { ar: 'مقترح ليك', en: 'For You' },
    problemBank: { ar: 'بنك المسائل', en: 'Problem Bank' },
    solves: { ar: 'حل', en: 'solves' },
    aiGenerated: { ar: 'مولّد بالذكاء الاصطناعي', en: 'AI Generated' },
  },
  auth: {
    welcomeBack: { ar: 'أهلاً بيك تاني', en: 'Welcome Back' },
    joinLeetStat: { ar: 'انضم لـ LeetStat', en: 'Join LeetStat' },
    continueJourney: { ar: 'كمّل رحلتك الإحصائية', en: 'Continue your statistical journey' },
    startBuilding: { ar: 'ابدأ ببناء الـ StatDNA بتاعك', en: 'Start building your StatDNA' },
    username: { ar: 'اسم المستخدم', en: 'Username' },
    email: { ar: 'البريد الإلكتروني', en: 'Email' },
    password: { ar: 'كلمة المرور', en: 'Password' },
    loading: { ar: 'جاري التحميل...', en: 'Loading...' },
    signIn: { ar: 'تسجيل الدخول', en: 'Sign In' },
    createAccount: { ar: 'إنشاء حساب', en: 'Create Account' },
    noAccount: { ar: 'معندكش حساب؟ ', en: "Don't have an account? " },
    haveAccount: { ar: 'عندك حساب بالفعل؟ ', en: 'Already have an account? ' },
    signUp: { ar: 'إنشاء حساب', en: 'Sign Up' },
  },
  dna: {
    title: { ar: 'الـ StatDNA بتاعك', en: 'Your StatDNA' },
    subtitle: {
      ar: 'بصمتك الإحصائية الفريدة — بتتطور مع كل مسألة بتحلها.',
      en: 'Your unique statistical fingerprint — evolving with every problem you solve.',
    },
    overall: { ar: 'الإجمالي', en: 'Overall' },
    accuracy: { ar: 'الدقة', en: 'Accuracy' },
    streak: { ar: 'التتابع', en: 'Streak' },
    days: { ar: 'يوم', en: 'days' },
    rank: { ar: 'الترتيب', en: 'Rank' },
    helixTitle: { ar: 'خريطة إتقان المواضيع', en: 'Topic Proficiency Helix' },
    recommendations: { ar: 'توصيات الذكاء الاصطناعي', en: 'AI Recommendations' },
    nextMilestones: { ar: 'المحطات القادمة', en: 'Next Milestones' },
  },
  problem: {
    loading: { ar: 'جاري التحميل...', en: 'Loading...' },
    aiGenerated: { ar: 'مولّد بالذكاء الاصطناعي', en: 'AI Generated' },
    question: { ar: 'السؤال:', en: 'Question:' },
    hideHint: { ar: 'إخفاء التلميح', en: 'Hide Hint' },
    needHint: { ar: 'محتاج تلميح؟', en: 'Need a Hint?' },
    running: { ar: 'جاري التشغيل...', en: 'Running...' },
    submitSolution: { ar: 'إرسال الحل', en: 'Submit Solution' },
    correct: { ar: 'إجابة صحيحة!', en: 'Correct!' },
    notQuite: { ar: 'مش صحيحة تمامًا', en: 'Not quite right' },
    score: { ar: 'النتيجة:', en: 'Score:' },
    chooseAnswer: { ar: 'اختر الإجابة الصحيحة', en: 'Choose the correct answer' },
    yourAnswer: { ar: 'إجابتك (رقم)', en: 'Your answer (number)' },
    writeSteps: { ar: 'اكتب خطوات حلك (اختياري)', en: 'Write your solution steps (optional)' },
    stepsPlaceholder: {
      ar: 'اكتب خطوة بخطوة إزاي وصلت للإجابة...',
      en: 'Write step by step how you reached the answer...',
    },
    aiStepFeedback: { ar: 'تقييم الذكاء الاصطناعي لخطواتك', en: "AI Feedback on Your Steps" },
    stepScore: { ar: 'درجة الخطوات:', en: 'Steps score:' },
    language: { ar: 'اللغة', en: 'Language' },
  },
  topics: {
    descriptive_stats: { ar: 'الإحصاء الوصفي', en: 'Descriptive Stats' },
    probability: { ar: 'الاحتمالات', en: 'Probability' },
    distributions: { ar: 'التوزيعات الاحتمالية', en: 'Distributions' },
    hypothesis_testing: { ar: 'اختبار الفرضيات', en: 'Hypothesis Testing' },
    regression: { ar: 'الانحدار', en: 'Regression' },
    anova: { ar: 'تحليل التباين', en: 'ANOVA' },
    experimental_design: { ar: 'تصميم التجارب', en: 'Experimental Design' },
    bayesian: { ar: 'الاستدلال البايزي', en: 'Bayesian' },
    time_series: { ar: 'السلاسل الزمنية', en: 'Time Series' },
  },
  difficulty: {
    easy: { ar: 'سهل', en: 'Easy' },
    medium: { ar: 'متوسط', en: 'Medium' },
    hard: { ar: 'صعب', en: 'Hard' },
  },
} as const

type Translations = typeof translations
type SectionKey = keyof Translations

export function useT() {
  const language = useLanguageStore((s) => s.language)

  function t<S extends SectionKey>(section: S, key: keyof Translations[S]): string {
    const entry = translations[section][key] as { ar: string; en: string }
    return entry[language]
  }

  return { t, language }
}
