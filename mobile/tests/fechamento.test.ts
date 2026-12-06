import { describe, expect, it } from 'vitest';

import { montarPagamentos, type Parte, resumir, valorSugerido } from '../src/domain/fechamento';

const pix = (valor: string): Parte => ({ formaId: 2, forma: 'Pix', tipo: 'outro', valor, entregue: '' });
const dinheiro = (valor: string, entregue = ''): Parte => ({
  formaId: 1,
  forma: 'Dinheiro',
  tipo: 'dinheiro',
  valor,
  entregue,
});

describe('resumo do fechamento', () => {
  it('sem forma escolhida, falta o total', () => {
    const r = resumir('50.00', []);
    expect(r).toMatchObject({ pago: '0.00', falta: '50.00', sobra: '0.00', troco: '0.00' });
    expect(r.problema).toBe('Escolha a forma de pagamento.');
  });

  it('pagamento dividido que fecha o total (cenário 5 do quickstart)', () => {
    const r = resumir('50.00', [pix('30,00'), dinheiro('20')]);
    expect(r).toMatchObject({ pago: '50.00', falta: '0.00', sobra: '0.00', troco: '0.00', problema: null });
  });

  it('mostra quanto falta e quanto sobra', () => {
    expect(resumir('50.00', [pix('30')])).toMatchObject({ falta: '20.00', sobra: '0.00' });
    expect(resumir('50.00', [pix('30'), dinheiro('25')])).toMatchObject({ falta: '0.00', sobra: '5.00' });
    expect(resumir('50.00', [pix('30'), dinheiro('25')]).problema).toBe('A soma passou do total.');
  });

  it('calcula o troco a partir do valor entregue em dinheiro', () => {
    const r = resumir('48.00', [pix('8'), dinheiro('40', '50,00')]);
    expect(r).toMatchObject({ troco: '10.00', problema: null });
  });

  it('recusa entregue menor que o valor e valores inválidos', () => {
    expect(resumir('40.00', [dinheiro('40', '30')]).problema).toBe(
      'O valor entregue é menor que o valor em dinheiro.',
    );
    expect(resumir('40.00', [dinheiro('40', 'abc')]).problema).toBe('Valor entregue inválido.');
    expect(resumir('40.00', [pix('')]).problema).toBe('Informe o valor em Pix.');
    expect(resumir('40.00', [pix('0')]).problema).toBe('Informe o valor em Pix.');
    expect(resumir('40.00', [pix('10,555')]).problema).toBe('Informe o valor em Pix.');
  });

  it('não soma float: 0,10 + 0,20 = 0,30', () => {
    expect(resumir('0.30', [pix('0,10'), dinheiro('0,20')]).problema).toBeNull();
  });

  it('sugere o total na primeira forma e o que falta nas seguintes', () => {
    expect(valorSugerido('48.00', [])).toBe('48,00');
    expect(valorSugerido('48.00', [pix('30')])).toBe('18,00');
    expect(valorSugerido('48.00', [pix('48')])).toBe('');
  });
});

describe('corpo do fechamento', () => {
  it('manda valor_entregue só em dinheiro com troco informado', () => {
    expect(montarPagamentos([pix('30,00'), dinheiro('20', '50')])).toEqual([
      { forma_pagamento_id: 2, valor: '30.00' },
      { forma_pagamento_id: 1, valor: '20.00', valor_entregue: '50.00' },
    ]);
    expect(montarPagamentos([dinheiro('20')])).toEqual([{ forma_pagamento_id: 1, valor: '20.00' }]);
  });

  it('ignora entregue fora do dinheiro', () => {
    expect(montarPagamentos([{ ...pix('10'), entregue: '20' }])).toEqual([{ forma_pagamento_id: 2, valor: '10.00' }]);
  });
});
