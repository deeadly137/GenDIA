/* Catálogo de doenças do GenDIA.
   `disponivel: true` só para o que a API analisa hoje (MODY, 7 genes em src/api/dados.py).
   As demais aparecem como "Em breve": o front não simula análises que a API não faz.
   Para ativar uma doença, a API precisa aceitar os genes dela e basta mudar `disponivel`. */
import { store } from './lib.js';

export const DOENCAS = [
  { id: 'mody', nome: 'Diabetes MODY', area: 'Endocrinologia', genes: ['ABCC8', 'GCK', 'HNF1A', 'HNF1B', 'HNF4A', 'INS', 'KCNJ11'], exemploMudanca: 'p.Ala454Glu', disponivel: true },
  { id: 'hf', nome: 'Hipercolesterolemia familiar', area: 'Cardiologia', genes: ['APOB', 'LDLR', 'PCSK9'], disponivel: false },
  { id: 'fc', nome: 'Fibrose cística', area: 'Pneumologia', genes: ['CFTR'], disponivel: false },
  { id: 'fcu', nome: 'Fenilcetonúria', area: 'Metabolismo', genes: ['PAH'], disponivel: false },
  { id: 'falc', nome: 'Doença falciforme', area: 'Hematologia', genes: ['HBB'], disponivel: false },
  { id: 'hemo', nome: 'Hemofilia A', area: 'Hematologia', genes: ['F8'], disponivel: false },
  { id: 'dmd', nome: 'Distrofia muscular de Duchenne', area: 'Neurologia', genes: ['DMD'], disponivel: false },
  { id: 'ame', nome: 'Atrofia muscular espinhal', area: 'Neurologia', genes: ['SMN1'], disponivel: false },
  { id: 'nf1', nome: 'Neurofibromatose tipo 1', area: 'Genética clínica', genes: ['NF1'], disponivel: false },
  { id: 'marfan', nome: 'Síndrome de Marfan', area: 'Genética clínica', genes: ['FBN1'], disponivel: false },
  { id: 'gaucher', nome: 'Doença de Gaucher', area: 'Metabolismo', genes: ['GBA1'], disponivel: false }
];

const KEY = 'gendia.doenca';
export const doencaPorId = id => DOENCAS.find(d => d.id === id) || DOENCAS[0];
export const doencaAtual = () => doencaPorId(store.get('localStorage', KEY, 'mody'));
export const selecionarDoenca = id => store.set('localStorage', KEY, doencaPorId(id).id);
