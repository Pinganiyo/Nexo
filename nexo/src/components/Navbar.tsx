import { NavLink } from 'react-router-dom';
import { useEffect, useState } from 'react';
import logo from '../nexo.png';
import { useAuth } from '../context/AuthContext';
import { AuthModal } from './AuthModal';
import './Navbar.css';

export const Navbar = () => {
    const [scrolled, setScrolled] = useState(false);
    const { user, signOut, profile } = useAuth();
    const [showAuthModal, setShowAuthModal] = useState(false);
    const [showProfileMenu, setShowProfileMenu] = useState(false);

    useEffect(() => {
        const handleScroll = () => {
            setScrolled(window.scrollY > 50);
        };

        window.addEventListener('scroll', handleScroll);
        return () => window.removeEventListener('scroll', handleScroll);
    }, []);

    const handleSignOut = async () => {
        await signOut();
        setShowProfileMenu(false);
    };

    return (
        <>
            <nav className={`navbar ${scrolled ? 'scrolled' : ''}`}>
                <NavLink to="/" className="nav-brand-container">
                    <img src={logo} alt="Nexo" className="nav-logo" />
                </NavLink>

                <div className="nav-right">
                    <div className="nav-links">
                        <NavLink to="/" className={({ isActive }) => `nav-link ${isActive ? 'active' : ''}`}>
                            Home
                        </NavLink>
                        <NavLink to="/search" className={({ isActive }) => `nav-link ${isActive ? 'active' : ''}`}>
                            Search
                        </NavLink>
                    </div>

                    {user ? (
                        <div className="nav-profile" onMouseEnter={() => setShowProfileMenu(true)} onMouseLeave={() => setShowProfileMenu(false)}>
                            <div className="profile-trigger">
                                <img
                                    src={profile?.avatar_url || user.user_metadata.avatar_url || "https://upload.wikimedia.org/wikipedia/commons/0/0b/Netflix-avatar.png"}
                                    alt="Profile"
                                    className="profile-avatar"
                                />
                            </div>

                            {showProfileMenu && (
                                <div className="profile-dropdown">
                                    <div className="dropdown-arrow"></div>
                                    <div className="dropdown-item user-info">
                                        Hello, {profile?.username || user.user_metadata.full_name || 'User'}
                                    </div>
                                    <NavLink to="/profile" className="dropdown-item" style={{ textDecoration: 'none', color: 'inherit' }}>
                                        Manage Profile
                                    </NavLink>
                                    <div className="dropdown-divider"></div>
                                    <button className="dropdown-item" onClick={handleSignOut}>
                                        Sign out of Nexo
                                    </button>
                                </div>
                            )}
                        </div>
                    ) : (
                        <button className="signin-btn" onClick={() => setShowAuthModal(true)}>
                            Sign In
                        </button>
                    )}
                </div>
            </nav>

            <AuthModal isOpen={showAuthModal} onClose={() => setShowAuthModal(false)} />
        </>
    );
};
