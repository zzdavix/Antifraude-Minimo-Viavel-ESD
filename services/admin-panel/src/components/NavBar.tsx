import { NavLink } from 'react-router-dom'

const linkClass = ({ isActive }: { isActive: boolean }) =>
  `text-sm font-medium ${isActive ? 'text-indigo-600' : 'text-gray-600 hover:text-gray-900'}`

export function NavBar() {
  return (
    <nav className="border-b border-gray-200 bg-white">
      <div className="mx-auto flex max-w-5xl gap-6 px-6 py-3">
        <NavLink to="/" end className={linkClass}>
          Fila de Quarentena
        </NavLink>
        <NavLink to="/flags" className={linkClass}>
          Feature Flags
        </NavLink>
        <NavLink to="/notifications" className={linkClass}>
          Notificações
        </NavLink>
      </div>
    </nav>
  )
}
