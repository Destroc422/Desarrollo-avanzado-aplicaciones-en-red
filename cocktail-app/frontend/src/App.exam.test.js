import React from 'react';
import { fireEvent, render, screen, waitFor, within } from '@testing-library/react';
import App from './App';
import { AuthProvider } from './features/auth/AuthContext';
import { getCurrentUser, login, register } from './api/auth';
import { getBusinessInfo, listServiceAddons, searchExternalRecipes } from './api/business';
import { listCocktails, listCocktailCategories } from './api/cocktails';
import { createOrder, getPaymentConfig, listMyOrders } from './api/orders';

jest.mock('./api/auth');
jest.mock('./api/business');
jest.mock('./api/cocktails');
jest.mock('./api/orders');

const customer = { username: 'cliente', full_name: 'Cliente de prueba', role: 'customer', address: 'Calle 12', city: 'Bogotá' };
const cocktail = { id: 3, name: 'Mojito', category: 'Clásicos', price_cop: 25000, description: 'Con hierbabuena' };
const addon = { id: 8, name: 'Entrega prioritaria', price_cop: 5000 };
const order = {
  id: 42, items: [{ name: cocktail.name, quantity: 2 }], addons: [addon], total_cop: 55000,
  delivery_address: 'Calle 12, Bogotá', payment_method: 'cash_on_delivery', payment_status: 'cash_on_delivery',
  status: 'received', created_at: '2026-01-01T12:00:00Z',
};

beforeEach(() => {
  jest.resetAllMocks();
  localStorage.clear();
  localStorage.setItem('grillo-cookie-notice', 'seen');
  window.history.replaceState({}, '', '/');
  window.scrollTo = jest.fn();
  getCurrentUser.mockResolvedValue(customer);
  getBusinessInfo.mockResolvedValue({ name: 'El Grillo', email: 'equipo@example.test' });
  listServiceAddons.mockResolvedValue([addon]);
  listCocktailCategories.mockResolvedValue(['Clásicos']);
  listCocktails.mockResolvedValue({ items: [cocktail] });
  listMyOrders.mockResolvedValue([]);
});

async function openApp() {
  render(<AuthProvider><App /></AuthProvider>);
  await screen.findByRole('button', { name: 'Agregar' });
}

async function openCart() {
  fireEvent.click(screen.getByRole('button', { name: 'Agregar' }));
  fireEvent.click(screen.getByRole('button', { name: /^Carrito, 1 productos?$/ }));
  return screen.findByRole('button', { name: 'Continuar con el pedido' });
}

test('completa el pedido contra entrega con cantidad, fecha y servicio', async () => {
  createOrder.mockResolvedValue(order);
  listMyOrders.mockResolvedValueOnce([]).mockResolvedValue([order]);
  await openApp();
  const proceed = await openCart();
  fireEvent.click(screen.getByRole('button', { name: 'Agregar uno de Mojito' }));
  fireEvent.click(proceed);
  const checkout = within(screen.getByRole('dialog', { name: 'Coordina tu pedido' }));
  expect(checkout.getByLabelText('Dirección de entrega').value).toBe('Calle 12, Bogotá');
  const scheduled = '2027-01-20T16:30';
  fireEvent.change(checkout.getByLabelText('Fecha y hora de entrega (opcional)'), { target: { value: scheduled } });
  fireEvent.change(checkout.getByLabelText('Instrucciones de entrega'), { target: { value: 'Timbre azul' } });
  fireEvent.click(checkout.getByRole('checkbox', { name: /Entrega prioritaria/ }));

  fireEvent.click(checkout.getByRole('button', { name: 'Crear pedido' }));

  expect(await screen.findByRole('heading', { name: 'Pedido #42' })).toBeTruthy();
  expect(createOrder).toHaveBeenCalledWith({
    items: [{ cocktail_id: 3, quantity: 2 }], addon_ids: [8], delivery_address: 'Calle 12, Bogotá',
    delivery_scheduled_at: new Date(scheduled).toISOString(), delivery_notes: 'Timbre azul',
    payment_method: 'cash_on_delivery',
  });
  expect(screen.queryByRole('dialog')).toBeNull();
  expect(JSON.parse(localStorage.getItem('grillo-cart'))).toEqual([]);
});

test('mantiene el pedido pendiente cuando Wompi no abre y permite reintentar', async () => {
  const unpaid = { ...order, payment_method: 'wompi', payment_status: 'pending' };
  createOrder.mockResolvedValue(unpaid);
  getPaymentConfig.mockRejectedValue(new Error('Servicio fuera de línea'));
  listMyOrders.mockResolvedValueOnce([]).mockResolvedValue([unpaid]);
  await openApp();
  fireEvent.click(await openCart());
  const checkout = within(screen.getByRole('dialog', { name: 'Coordina tu pedido' }));
  fireEvent.change(checkout.getByLabelText('Método de pago'), { target: { value: 'wompi' } });

  fireEvent.click(checkout.getByRole('button', { name: 'Crear pedido' }));

  expect(await screen.findByText(/pendiente de pago/)).toBeTruthy();
  fireEvent.click(screen.getByRole('button', { name: 'Continuar pago en línea' }));
  expect((await screen.findByRole('alert')).textContent).toContain('No fue posible iniciar el pago.');
  expect(getPaymentConfig.mock.calls).toEqual([[42], [42]]);
  expect(createOrder).toHaveBeenCalledTimes(1);
});

test('pide autenticación al intentar finalizar un carrito anónimo', async () => {
  getCurrentUser.mockRejectedValue(new Error('Sin sesión'));
  login.mockRejectedValueOnce({ response: { data: { detail: 'Credenciales incorrectas' } } }).mockResolvedValue(customer);
  await openApp();
  fireEvent.click(await openCart());
  const dialog = within(screen.getByRole('dialog', { name: 'Iniciar sesión' }));
  fireEvent.change(dialog.getByLabelText('Usuario'), { target: { value: 'cliente' } });
  fireEvent.change(dialog.getByLabelText('Contraseña'), { target: { value: 'valor-solo-prueba' } });

  fireEvent.click(dialog.getByRole('button', { name: 'Entrar' }));
  expect(await dialog.findByText('Credenciales incorrectas')).toBeTruthy();
  fireEvent.click(dialog.getByRole('button', { name: 'Entrar' }));

  await waitFor(() => expect(screen.queryByRole('dialog')).toBeNull());
  expect(login).toHaveBeenLastCalledWith({ username: 'cliente', password: 'valor-solo-prueba' });
  expect(screen.getByText('Continuar con el pedido')).toBeTruthy();
  expect(createOrder).not.toHaveBeenCalled();
});

test('registra un cliente y conserva el carrito al cerrar el formulario', async () => {
  getCurrentUser.mockRejectedValue(new Error('Sin sesión'));
  register.mockRejectedValueOnce(new Error('Cuenta duplicada')).mockResolvedValue(customer);
  await openApp();
  await openCart();
  fireEvent.click(screen.getByRole('button', { name: 'Crear cuenta para continuar' }));
  const dialog = within(screen.getByRole('dialog', { name: 'Crear cuenta' }));
  const fields = [
    ['Nombre completo', 'Cliente de prueba'], ['Usuario', 'cliente'], ['Correo electrónico', 'cliente@example.test'],
    ['Teléfono', '3000000000'], ['Documento de identidad', '10000000'], ['Ciudad', 'Bogotá'], ['Dirección', 'Calle 12'],
    [/Contraseña/, 'valor-solo-prueba'],
  ];
  for (const [label, value] of fields) fireEvent.change(dialog.getByLabelText(label), { target: { value } });

  fireEvent.click(dialog.getByRole('button', { name: 'Crear cuenta' }));
  expect(await dialog.findByText('No fue posible crear la cuenta.')).toBeTruthy();
  fireEvent.click(dialog.getByRole('button', { name: 'Crear cuenta' }));

  await waitFor(() => expect(screen.queryByRole('dialog')).toBeNull());
  expect(register).toHaveBeenLastCalledWith(expect.objectContaining({ city: 'Bogotá', username: 'cliente' }));
  expect(screen.getByRole('button', { name: /^Carrito, 1 productos?$/ })).toBeTruthy();
});

test('muestra las recetas externas como consulta sin agregarlas al carrito', async () => {
  searchExternalRecipes.mockResolvedValue({ items: [{ idDrink: '1', strDrink: 'Daiquiri', strIngredient1: 'Ron', strMeasure1: '45 ml' }] });
  await openApp();
  fireEvent.click(screen.getByRole('link', { name: 'Recetas' }));
  fireEvent.change(screen.getByPlaceholderText('Busca por nombre…'), { target: { value: ' Daiquiri ' } });

  fireEvent.click(screen.getByRole('button', { name: 'Buscar' }));
  fireEvent.click(await screen.findByRole('button', { name: 'Ver ingredientes' }));

  const recipe = within(screen.getByRole('dialog', { name: 'Daiquiri' }));
  expect(recipe.getByText('Ron')).toBeTruthy();
  expect(recipe.getByText('45 ml')).toBeTruthy();
  expect(recipe.queryByRole('button', { name: 'Agregar al carrito' })).toBeNull();
  expect(searchExternalRecipes).toHaveBeenCalledWith({ search: 'Daiquiri' });
});
