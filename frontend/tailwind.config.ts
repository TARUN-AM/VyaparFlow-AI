import type { Config } from 'tailwindcss';
const config: Config = { content: ['./src/**/*.{js,ts,jsx,tsx,mdx}'], theme: { extend: { colors: { canvas: '#F5F5F5', forest: '#14201B', saffron: '#FF8A1F' }, maxWidth: { content: '88rem' }, borderRadius: { '2xl': '1rem' } } }, plugins: [] };
export default config;
