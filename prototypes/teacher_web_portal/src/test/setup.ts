import '@testing-library/jest-dom/vitest'

/**
 * jsdom no implementa ResizeObserver ni matchMedia, que React Flow y los componentes
 * responsivos necesitan. Se declaran versiones mínimas para poder probar la interfaz.
 */
class ResizeObserverStub {
  observe(): void {}
  unobserve(): void {}
  disconnect(): void {}
}

if (!('ResizeObserver' in globalThis)) {
  Object.defineProperty(globalThis, 'ResizeObserver', { value: ResizeObserverStub, writable: true })
}

if (!window.matchMedia) {
  Object.defineProperty(window, 'matchMedia', {
    writable: true,
    value: (query: string) => ({
      matches: false,
      media: query,
      onchange: null,
      addListener: () => {},
      removeListener: () => {},
      addEventListener: () => {},
      removeEventListener: () => {},
      dispatchEvent: () => false,
    }),
  })
}

if (!globalThis.URL.createObjectURL) {
  Object.defineProperty(globalThis.URL, 'createObjectURL', { value: () => 'blob:mock', writable: true })
  Object.defineProperty(globalThis.URL, 'revokeObjectURL', { value: () => {}, writable: true })
}
