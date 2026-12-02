import React from 'react';
import { fireEvent, render, screen, waitFor, within } from '@testing-library/react';
import AdminPanel from './AdminPanel';
import { createCocktail, deleteCocktail, listCocktailsAdmin, updateCocktail, uploadCocktailImage } from '../../api/cocktails';
import { createServiceAddon, deleteServiceAddon, listServiceAddonsAdmin, updateServiceAddon } from '../../api/business';
import { listAllOrders, updateOrderStatus } from '../../api/orders';

jest.mock('../../api/cocktails');
jest.mock('../../api/business');
jest.mock('../../api/orders');

const product = {
  id: 3, name: 'Mojito', category: 'Clásicos', description: 'Con hierbabuena', instructions: '',
  price_cop: 25000, image: '', is_available: true,
  ingredients: [{ name: 'Limón', quantity: 1, unit: 'unidad', unit_cost_cop: 800 }],
};
const addon = { id: 8, name: 'Entrega prioritaria', description: 'Preferente', price_cop: 5000, is_active: true };
const order = { id: 42, status: 'received', items: [{ name: 'Mojito', quantity: 2 }], total_cop: 50000 };

beforeEach(() => {
  jest.resetAllMocks();
  listCocktailsAdmin.mockResolvedValue([product]);
  listServiceAddonsAdmin.mockResolvedValue([addon]);
  listAllOrders.mockResolvedValue([order]);
  window.scrollTo = jest.fn();
});

test('edita un producto con costos y texto alternativo', async () => {
  updateCocktail.mockResolvedValue(product);
  render(<AdminPanel />);
  fireEvent.click(await screen.findByRole('button', { name: 'Editar' }));
  expect(screen.getByLabelText('Ingredientes y costos').value).toBe('Limón|1|unidad|800');
  fireEvent.change(screen.getByLabelText('Precio de venta (COP)'), { target: { value: '27000' } });
  fireEvent.change(screen.getByLabelText('Ingredientes y costos'), { target: { value: 'Limón | 1.5 | unidad | 800' } });
  fireEvent.change(screen.getByLabelText('Texto alternativo de la imagen'), { target: { value: ' Mojito con hielo ' } });
  fireEvent.click(screen.getByRole('checkbox', { name: 'Disponible en el menú' }));

  fireEvent.click(screen.getByRole('button', { name: 'Guardar producto' }));

  expect(await screen.findByText('Producto guardado.')).toBeTruthy();
  expect(updateCocktail).toHaveBeenCalledWith(3, expect.objectContaining({
    price_cop: 27000, image_alt: 'Mojito con hielo', is_available: false,
    ingredients: [{ name: 'Limón', quantity: 1.5, unit: 'unidad', unit_cost_cop: 800 }],
  }));
});

test('informa que el producto quedó guardado si falla la carga de su imagen', async () => {
  const image = new File(['imagen'], 'daiquiri.webp', { type: 'image/webp' });
  createCocktail.mockResolvedValue({ id: 90 });
  uploadCocktailImage.mockRejectedValue(new Error('Carga interrumpida'));
  render(<AdminPanel />);
  await screen.findByText('Mojito');
  for (const [label, value] of [
    ['Nombre', ' Daiquiri '], ['Categoría', 'Clásicos'], ['Precio de venta (COP)', '30000'],
    ['Descripción', 'Con limón'], ['Ingredientes y costos', 'Ron|30|ml|50'],
    ['Preparación', 'Agitar con hielo'], ['URL de imagen existente (opcional)', '/mojito.webp'],
  ]) fireEvent.change(screen.getByLabelText(label), { target: { value } });
  fireEvent.change(screen.getByLabelText(/Subir imagen/), { target: { files: [image] } });

  fireEvent.click(screen.getByRole('button', { name: 'Guardar producto' }));

  expect((await screen.findByRole('alert')).textContent).toContain('El producto se guardó, pero la imagen no pudo cargarse.');
  expect(createCocktail).toHaveBeenCalledWith(expect.objectContaining({ name: 'Daiquiri', price_cop: 30000 }));
  expect(uploadCocktailImage).toHaveBeenCalledWith(90, image);
  expect(screen.getByLabelText('Nombre').value).toBe('');
});

test('pide confirmación antes de retirar un producto', async () => {
  const confirm = jest.spyOn(window, 'confirm').mockReturnValueOnce(false).mockReturnValueOnce(true);
  try {
    render(<AdminPanel />);
    const remove = await screen.findByRole('button', { name: 'Eliminar' });
    fireEvent.click(remove);
    expect(deleteCocktail).not.toHaveBeenCalled();

    fireEvent.click(remove);

    expect(await screen.findByText('Producto eliminado.')).toBeTruthy();
    expect(deleteCocktail).toHaveBeenCalledWith(3);
  } finally {
    confirm.mockRestore();
  }
});

test('edita, crea y desactiva servicios con sus datos normalizados', async () => {
  render(<AdminPanel />);
  fireEvent.click(screen.getByRole('tab', { name: 'Servicios' }));
  fireEvent.click(await screen.findByRole('button', { name: 'Editar' }));
  fireEvent.change(screen.getByLabelText('Precio (COP)'), { target: { value: '6100' } });

  fireEvent.click(screen.getByRole('button', { name: 'Actualizar servicio' }));
  await screen.findByText('Servicio adicional guardado.');
  expect(updateServiceAddon).toHaveBeenCalledWith(8, { name: 'Entrega prioritaria', description: 'Preferente', price_cop: 6100, is_active: true });

  fireEvent.change(screen.getByLabelText('Nombre'), { target: { value: ' Empaque ' } });
  fireEvent.change(screen.getByLabelText('Precio (COP)'), { target: { value: '2500' } });
  fireEvent.change(screen.getByLabelText('Descripción'), { target: { value: ' Regalo ' } });
  fireEvent.click(screen.getByRole('button', { name: 'Agregar servicio' }));
  await waitFor(() => expect(screen.getByLabelText('Nombre').value).toBe(''));
  expect(createServiceAddon).toHaveBeenCalledWith({ name: 'Empaque', description: 'Regalo', price_cop: 2500, is_active: true });

  listServiceAddonsAdmin.mockResolvedValue([{ ...addon, is_active: false }]);
  fireEvent.click(screen.getByRole('button', { name: 'Desactivar' }));
  await screen.findByText(/Inactivo/);
  expect(deleteServiceAddon).toHaveBeenCalledWith(8);
  expect(screen.queryByRole('button', { name: 'Desactivar' })).toBeNull();
});

test('expone el error de un cambio de estado y confirma el siguiente intento', async () => {
  updateOrderStatus.mockRejectedValueOnce({ response: { data: { detail: 'Pago pendiente' } } }).mockResolvedValue({});
  render(<AdminPanel />);
  fireEvent.click(await screen.findByRole('tab', { name: 'Pedidos (1)' }));
  const table = within(screen.getByRole('main'));
  fireEvent.change(table.getByRole('combobox', { name: 'Estado' }), { target: { value: 'confirmed' } });
  expect((await table.findByRole('alert')).textContent).toBe('Pago pendiente');

  listAllOrders.mockResolvedValue([{ ...order, status: 'preparing' }]);
  fireEvent.change(table.getByRole('combobox', { name: 'Estado' }), { target: { value: 'preparing' } });

  expect(await table.findByText('Estado del pedido actualizado.')).toBeTruthy();
  expect(table.getByRole('combobox', { name: 'Estado' }).value).toBe('preparing');
  expect(updateOrderStatus.mock.calls).toEqual([[42, 'confirmed'], [42, 'preparing']]);
});
