// Firebase Web SDK loaded as official ES modules from Google's CDN.
// This keeps the starter ZIP installable without a prebuilt node_modules directory.
const [{ initializeApp }, authSdk] = await Promise.all([
  import('https://www.gstatic.com/firebasejs/11.1.0/firebase-app.js'),
  import('https://www.gstatic.com/firebasejs/11.1.0/firebase-auth.js'),
]);
// Firebase web configuration is public client configuration. Prefer Vite environment
// overrides so each deployment can use its own Firebase project without editing source.
const firebaseConfig = {
  apiKey: import.meta.env.VITE_FIREBASE_API_KEY || 'AIzaSyCugx-sk5icS4CMZhqVKzfy7SSit6HTar0',
  authDomain: import.meta.env.VITE_FIREBASE_AUTH_DOMAIN || 'harness-d310b.firebaseapp.com',
  projectId: import.meta.env.VITE_FIREBASE_PROJECT_ID || 'harness-d310b',
  storageBucket: import.meta.env.VITE_FIREBASE_STORAGE_BUCKET || 'harness-d310b.firebasestorage.app',
  messagingSenderId: import.meta.env.VITE_FIREBASE_MESSAGING_SENDER_ID || '757596380738',
  appId: import.meta.env.VITE_FIREBASE_APP_ID || '1:757596380738:web:7073696af230232ef357db',
  measurementId: import.meta.env.VITE_FIREBASE_MEASUREMENT_ID || 'G-775MVBN13Y',
};
const app = initializeApp(firebaseConfig);
export const auth = authSdk.getAuth(app);
export const googleProvider = new authSdk.GoogleAuthProvider();
export const appleProvider = new authSdk.OAuthProvider('apple.com');
export const {
  onAuthStateChanged, createUserWithEmailAndPassword, signInWithEmailAndPassword,
  signInWithPopup, sendEmailVerification, sendPasswordResetEmail, updateProfile,
  reload, signOut,
} = authSdk;
