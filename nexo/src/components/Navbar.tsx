import { NavLink } from 'react-router-dom';
import { useEffect, useState } from 'react';
import logo from '../nexo.png';
import './Navbar.css';

export const Navbar = () => {
    const [scrolled, setScrolled] = useState(false);

    useEffect(() => {
        const handleScroll = () => {
            setScrolled(window.scrollY > 50);
        };

        window.addEventListener('scroll', handleScroll);
        return () => window.removeEventListener('scroll', handleScroll);
    }, []);

    return (
        <nav className={`navbar ${scrolled ? 'scrolled' : ''}`}>
            <NavLink to="/" className="nav-brand-container">
                <img src={logo} alt="Nexo" className="nav-logo" />
            </NavLink>

            <div className="nav-links">
                <NavLink to="/" className={({ isActive }) => `nav-link ${isActive ? 'active' : ''}`}>
                    Home
                </NavLink>
                <NavLink to="/search" className={({ isActive }) => `nav-link ${isActive ? 'active' : ''}`}>
                    Search
                </NavLink>
            </div>
        </nav>
    );
};
