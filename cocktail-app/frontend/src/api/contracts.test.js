import api, { API_BASE_URL, AUTH_UNAUTHORIZED_EVENT, getApiErrorMessage } from './http';
import * as auth from './auth';
import * as cocktails from './cocktails';
import * as business from './business';
import * as orders from './orders';
import { FALLBACK_COCKTAIL_IMAGE, resolveImageUrl } from '../utils/images';

const responseData = { id: 42, name: 'Resultado de prueba' };
const payload = { name: 'Mojito' };
const params = { search: 'Mojito' };
const originalAdapter = api.defaults.adapter;
let adapter;

beforeEach(() => {
  adapter = jest.fn(async (config) => ({ config, data: responseData, status: 200, statusText: 'OK' }));
  api.defaults.adapter = adapter;
});

afterEach(() => {
  api.defaults.adapter = originalAdapter;
});

test.each([
  ['registro', () => auth.register(payload), 'post', '/auth/register'],
  ['sesión actual', auth.getCurrentUser, 'get', '/auth/me'],
  ['catálogo', cocktails.listCocktails, 'get', '/cocktails'],
  ['categorías', cocktails.listCocktailCategories, 'get', '/cocktails/categories'],
  ['detalle', () => cocktails.getCocktail(42), 'get', '/cocktails/42'],
  ['catálogo administrativo', cocktails.listCocktailsAdmin, 'get', '/cocktails/admin'],
  ['crear cóctel', () => cocktails.createCocktail(payload), 'post', '/cocktails'],
  ['editar cóctel', () => cocktails.updateCocktail(42, payload), 'put', '/cocktails/42'],
  ['información del negocio', business.getBusinessInfo, 'get', '/business-info'],
  ['servicios publicados', business.listServiceAddons, 'get', '/service-addons'],
  ['servicios administrativos', business.listServiceAddonsAdmin, 'get', '/service-addons/admin'],
  ['crear servicio', () => business.createServiceAddon(payload), 'post', '/service-addons'],
  ['editar servicio', () => business.updateServiceAddon(42, payload), 'put', '/service-addons/42'],
  ['recetario externo', () => business.searchExternalRecipes(params), 'get', '/external-catalog/recipes'],
  ['crear pedido', () => orders.createOrder(payload), 'post', '/orders'],
  ['pedidos del cliente', orders.listMyOrders, 'get', '/orders/mine'],
  ['pedidos administrativos', orders.listAllOrders, 'get', '/orders/admin'],
  ['preparar pago', () => orders.getPaymentConfig(42), 'get', '/orders/42/payment-config'],
  ['actualizar pedido', () => orders.updateOrderStatus(42, 'delivered'), 'patch', '/orders/42/status'],
])('%s usa el contrato HTTP y devuelve el cuerpo de la respuesta', async (name, action, method, url) => {
  await expect(action()).resolves.toEqual(responseData);

  expect(adapter).toHaveBeenCalledWith(expect.objectContaining({ method, url, withCredentials: true }));
});

test('envía las credenciales como formulario y cierra la sesión', async () => {
  await auth.login({ username: 'cliente de prueba', password: 'valor-solo-prueba' });
  await auth.logout();

  const loginRequest = adapter.mock.calls[0][0];
  expect(loginRequest).toMatchObject({ method: 'post', url: '/auth/token' });
  expect(loginRequest.headers.get('Content-Type')).toBe('application/x-www-form-urlencoded');
  expect(new URLSearchParams(loginRequest.data).get('username')).toBe('cliente de prueba');
  expect(adapter.mock.calls[1][0]).toMatchObject({ method: 'post', url: '/auth/logout' });
});

test('envía los filtros, el nuevo estado y el archivo en los formatos esperados', async () => {
  const image = new File(['imagen'], 'mojito.webp', { type: 'image/webp' });
  await cocktails.listCocktails({ ...params, page: 2 });
  await orders.updateOrderStatus(42, 'delivered');
  await cocktails.uploadCocktailImage(42, image);

  expect(adapter.mock.calls[0][0].params).toEqual({ search: 'Mojito', page: 2 });
  expect(JSON.parse(adapter.mock.calls[1][0].data)).toEqual({ status: 'delivered' });
  const upload = adapter.mock.calls[2][0];
  expect(upload.url).toBe('/uploads/cocktail/42');
  expect(upload.data.get('file')).toEqual(image);
});

test('usa DELETE para la baja de productos y servicios', async () => {
  await cocktails.deleteCocktail(42);
  await business.deleteServiceAddon(43);

  expect(adapter.mock.calls.map(([{ method, url }]) => [method, url])).toEqual([
    ['delete', '/cocktails/42'], ['delete', '/service-addons/43'],
  ]);
});

test('solo una respuesta 401 notifica el vencimiento de sesión y conserva el error original', async () => {
  const unauthorized = { response: { status: 401 } };
  const unavailable = { response: { status: 503 } };
  const onUnauthorized = jest.fn();
  window.addEventListener(AUTH_UNAUTHORIZED_EVENT, onUnauthorized);
  adapter.mockRejectedValueOnce(unauthorized).mockRejectedValueOnce(unavailable);
  try {
    await expect(auth.getCurrentUser()).rejects.toBe(unauthorized);
    await expect(auth.getCurrentUser()).rejects.toBe(unavailable);
    expect(onUnauthorized).toHaveBeenCalledTimes(1);
  } finally {
    window.removeEventListener(AUTH_UNAUTHORIZED_EVENT, onUnauthorized);
  }
});

test('muestra mensajes de validación y resuelve imágenes locales o externas', () => {
  expect(getApiErrorMessage({ response: { data: { detail: [{ msg: 'Falta la cantidad' }, { message: 'Falta la dirección' }] } } }))
    .toBe('Falta la cantidad. Falta la dirección');
  expect(getApiErrorMessage({ response: { data: { message: 'Servicio en pausa' } } })).toBe('Servicio en pausa');
  expect(getApiErrorMessage(new Error(), 'Error de conexión')).toBe('Error de conexión');
  expect(resolveImageUrl()).toBe(FALLBACK_COCKTAIL_IMAGE);
  expect(resolveImageUrl('uploads/mojito.webp')).toBe(new URL('/uploads/mojito.webp', API_BASE_URL).href);
  expect(resolveImageUrl('https://example.test/mojito.webp')).toBe('https://example.test/mojito.webp');
});
