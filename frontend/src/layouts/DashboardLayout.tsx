import { useState, useEffect, useRef } from 'react'
import { ChevronDown, ChevronRight, LogOut, Menu, PanelLeft, X } from 'lucide-react'
import { Link, NavLink, Outlet, useLocation } from 'react-router-dom'
import { useAdmin, useAuth } from '../hooks/useAuth'
import { initials } from '../utils/format'
import { upcoming, workspace } from '../routes/navigation'
import { Confirm, Modal } from '../components/UI'
import { ToastProvider } from '../context/ToastProvider'

function Sidebar({ close, signOut }: { close?: () => void; signOut: () => void }) {
  return (
    <div className="sidebar">
      <div className="brand-row">
        <Link className="brand" to="/dashboard" aria-label="SupportAI overview" onClick={close}>
          <img src="/favicon.svg" alt="" />
          <span>SupportAI</span>
        </Link>
        {close && (
          <button className="icon" aria-label="Close navigation" onClick={close}>
            <X />
          </button>
        )}
      </div>
      <nav aria-label="Main">
        <h2>Workspace</h2>
        {workspace.map(({ path, label, icon: Icon }) => (
          <NavLink key={path} to={path} onClick={close} title={label} aria-label={label}>
            <Icon />
            <span>{label}</span>
          </NavLink>
        ))}
        <h2>Coming Soon</h2>
        {upcoming.map(({ path, label, icon: Icon }) => (
          <NavLink
            key={path}
            to={path}
            onClick={close}
            title={label + ' · Coming Soon'}
            aria-label={label + ' · Coming Soon'}
          >
            <Icon />
            <span>{label}</span>
          </NavLink>
        ))}
      </nav>
      <button className="logout" title="Log out" aria-label="Log out" onClick={signOut}>
        <LogOut />
        <span>Log out</span>
      </button>
    </div>
  )
}

function Drawer({ close, signOut }: { close: () => void; signOut: () => void }) {
  const ref = useRef<HTMLDialogElement>(null)
  useEffect(() => {
    const drawer = ref.current!
    drawer.showModal()
    return () => drawer.close()
  }, [])
  return (
    <dialog
      className="drawer"
      aria-label="Navigation"
      ref={ref}
      onCancel={close}
      onClick={(event) => {
        if (event.target === ref.current) close()
      }}
    >
      <Sidebar close={close} signOut={signOut} />
    </dialog>
  )
}

export default function DashboardLayout() {
  const { user } = useAdmin()
  const { logout } = useAuth()
  const { pathname } = useLocation()
  const [collapsed, setCollapsed] = useState(false)
  const [dialog, setDialog] = useState<'navigation' | 'profile' | 'logout'>()
  const close = () => setDialog(undefined)
  const signOut = () => setDialog('logout')
  const section = [...workspace, ...upcoming].find(
    (item) => pathname.split('/')[1] === item.path.slice(1),
  )
  const main = useRef<HTMLElement>(null)

  useEffect(() => {
    window.scrollTo(0, 0)
    main.current?.focus({ preventScroll: true })
    document.title = `${section?.label ?? 'Dashboard'} · SupportAI`
    return () => {
      document.title = 'SupportAI · Super Admin'
    }
  }, [pathname, section])

  return (
    <ToastProvider>
      <div className={collapsed ? 'shell collapsed' : 'shell'}>
        <aside>
          <Sidebar signOut={signOut} />
        </aside>
        <div className="workspace">
          <header className="topbar">
            <button
              className="icon desktop"
              onClick={() => setCollapsed(!collapsed)}
              aria-expanded={!collapsed}
              aria-label={collapsed ? 'Expand sidebar' : 'Collapse sidebar'}
            >
              <PanelLeft />
            </button>
            <button
              className="icon mobile"
              aria-label="Open navigation"
              onClick={() => setDialog('navigation')}
            >
              <Menu />
            </button>
            <span className="crumb">
              Super Admin <ChevronRight />
            </span>
            <span className="font-medium">{section?.label}</span>
            <button
              className="profile"
              onClick={() => setDialog('profile')}
              aria-label="View profile"
              aria-haspopup="dialog"
            >
              <span className="avatar">{initials(user.full_name)}</span>
              <span className="profile-name">
                {user.full_name}
                <small>Super Admin</small>
              </span>
              <ChevronDown />
            </button>
          </header>
          <main className="content" ref={main} tabIndex={-1}>
            <Outlet />
          </main>
        </div>
      </div>
      {dialog === 'navigation' && <Drawer close={close} signOut={signOut} />}
      {dialog === 'profile' && (
        <Modal title="Your profile" close={close}>
          <div className="flex gap-3 items-center">
            <span className="avatar">{initials(user.full_name)}</span>
            <div>
              <h2>{user.full_name}</h2>
              <p className="muted">Super Admin</p>
            </div>
          </div>
          <button className="btn" onClick={signOut}>
            <LogOut />
            Log out
          </button>
        </Modal>
      )}
      {dialog === 'logout' && (
        <Confirm title="Log out?" action="Log out" close={close} confirm={logout}>
          This will end your session and clear your test conversation.
        </Confirm>
      )}
    </ToastProvider>
  )
}
