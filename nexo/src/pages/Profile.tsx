
import { useState, useEffect, useCallback } from 'react';
import { useAuth } from '../context/AuthContext';
import { supabase } from '../lib/supabase';
import { useNavigate } from 'react-router-dom';
import { Camera, Loader, X, Check } from 'lucide-react';
import Cropper from 'react-easy-crop';
import getCroppedImg from '../utils/cropImage';
import './Profile.css';

export const Profile = () => {
    const { user } = useAuth();
    const navigate = useNavigate();

    const [loading, setLoading] = useState(false);
    const [fullName, setFullName] = useState('');
    const [nationality, setNationality] = useState('en');
    const [avatarUrl, setAvatarUrl] = useState('');
    const [uploading, setUploading] = useState(false);

    // Crop State
    const [imageSrc, setImageSrc] = useState<string | null>(null);
    const [crop, setCrop] = useState({ x: 0, y: 0 });
    const [zoom, setZoom] = useState(1);
    const [croppedAreaPixels, setCroppedAreaPixels] = useState<any>(null);
    const [isCropping, setIsCropping] = useState(false);

    useEffect(() => {
        if (user) {
            getProfile();
        }
    }, [user]);

    const getProfile = async () => {
        try {
            setLoading(true);
            if (!user) return;

            // Get profile data from Supabase DB
            const { data, error } = await supabase
                .from('profiles')
                .select('*')
                .eq('id', user.id)
                .single();

            if (error && error.code !== 'PGRST116') {
                throw error;
            }

            if (data) {
                setFullName(data.username || '');
                setNationality(data.nationality || 'en');
                setAvatarUrl(data.avatar_url || '');
            } else {
                // Determine default from metadata if profile incomplete
                setFullName(user.user_metadata?.full_name || '');
                setAvatarUrl(user.user_metadata?.avatar_url || '');
            }
        } catch (error) {
            console.error('Error loading profile:', error);
        } finally {
            setLoading(false);
        }
    };

    const updateProfile = async () => {
        try {
            setLoading(true);
            if (!user) return;

            const updates = {
                id: user.id,
                username: fullName,
                nationality,
                avatar_url: avatarUrl,
                updated_at: new Date().toISOString(),
            };

            const { error } = await supabase.from('profiles').upsert(updates);

            if (error) {
                throw error;
            }

            // Optionally update Auth Metadata too for faster access in some places
            await supabase.auth.updateUser({
                data: { full_name: fullName, avatar_url: avatarUrl }
            });

            alert('Profile updated successfully!');
            window.location.reload();
        } catch (error) {
            console.error('Error updating profile:', error);
            alert('Error updating profile');
        } finally {
            setLoading(false);
        }
    };

    const onFileChange = async (e: React.ChangeEvent<HTMLInputElement>) => {
        if (e.target.files && e.target.files.length > 0) {
            const file = e.target.files[0];
            const imageDataUrl = await readFile(file);
            setImageSrc(imageDataUrl as string);
            setIsCropping(true);
            // Reset file input value so same file can be selected again if needed
            e.target.value = '';
        }
    };

    const readFile = (file: File) => {
        return new Promise((resolve) => {
            const reader = new FileReader();
            reader.addEventListener('load', () => resolve(reader.result));
            reader.readAsDataURL(file);
        })
    }

    const onCropComplete = useCallback((croppedArea: any, croppedAreaPixels: any) => {
        setCroppedAreaPixels(croppedAreaPixels);
    }, []);

    const uploadCroppedImage = async () => {
        if (!imageSrc || !croppedAreaPixels) return;
        try {
            setUploading(true);
            const croppedBlob = await getCroppedImg(imageSrc, croppedAreaPixels);
            if (!croppedBlob) throw new Error("Failed to crop image");

            // Upload
            if (!user) return;

            const fileName = `${user.id}-${Date.now()}.jpg`;
            const filePath = `${fileName}`;

            // Upload via Supabase
            // Note: If you get "new row violates row-level security policy", you need to add a default INSERT policy for authenticated users to the 'avatars' bucket in Supabase Dashboard -> Storage -> Policies.
            const { error: uploadError } = await supabase.storage
                .from('avatars')
                .upload(filePath, croppedBlob, {
                    contentType: 'image/jpeg',
                    upsert: true
                });

            if (uploadError) {
                console.error("Supabase Upload Error:", uploadError);
                throw uploadError;
            }

            const { data } = supabase.storage.from('avatars').getPublicUrl(filePath);
            setAvatarUrl(data.publicUrl);
            setIsCropping(false);
            setImageSrc(null);

        } catch (e: any) {
            console.error('Upload failed:', e);
            alert(`Error uploading: ${e.message || e.error_description || "Please check browser console"}. NOTE: If "new row violates RLS", please check Storage Policies in Supabase.`);
        } finally {
            setUploading(false);
        }
    }

    return (
        <div className="profile-page">
            <div className="profile-container">
                <div className="profile-panel">
                    <div className="profile-header">
                        <h1>Edit Profile</h1>
                    </div>

                    <div className="profile-content">
                        {/* Avatar Section */}
                        <div className="avatar-section">
                            <img
                                src={avatarUrl || "https://upload.wikimedia.org/wikipedia/commons/0/0b/Netflix-avatar.png"}
                                alt="Avatar"
                                className="avatar-preview"
                            />
                            <label className="avatar-overlay" htmlFor="avatar-upload">
                                {uploading ? <Loader className="animate-spin text-white" /> : <Camera size={32} className="avatar-edit-icon" />}
                            </label>
                            <input
                                type="file"
                                id="avatar-upload"
                                accept="image/*"
                                onChange={onFileChange}
                                style={{ display: 'none' }}
                                disabled={uploading || isCropping}
                            />
                        </div>

                        {/* Form Section */}
                        <div className="form-section">
                            <div className="form-group">
                                <label>Profile Name</label>
                                <input
                                    type="text"
                                    className="nexo-input"
                                    value={fullName}
                                    onChange={(e) => setFullName(e.target.value)}
                                    placeholder="Enter your name"
                                />
                            </div>

                            <div className="form-group">
                                <label>Language / Nationality</label>
                                <select
                                    className="nexo-select"
                                    value={nationality}
                                    onChange={(e) => setNationality(e.target.value)}
                                >
                                    <option value="en">English (Global)</option>
                                    <option value="es">Español (Latam/Spain)</option>
                                </select>
                                <span style={{ fontSize: '0.8rem', color: '#666' }}>
                                    This affects recommendation titles and UI language.
                                </span>
                            </div>

                            <div className="action-buttons">
                                <button className="save-btn" onClick={updateProfile} disabled={loading}>
                                    {loading ? 'Saving...' : 'Save'}
                                </button>
                                <button className="cancel-btn" onClick={() => navigate('/')}>
                                    Cancel
                                </button>
                            </div>
                        </div>
                    </div>
                </div>
            </div>

            {/* Cropper Modal */}
            {isCropping && imageSrc && (
                <div className="cropper-modal">
                    <div className="cropper-container">
                        <div className="cropper-wrapper">
                            <Cropper
                                image={imageSrc}
                                crop={crop}
                                zoom={zoom}
                                aspect={1}
                                onCropChange={setCrop}
                                onCropComplete={onCropComplete}
                                onZoomChange={setZoom}
                            />
                        </div>
                        <div className="cropper-controls">
                            <button className="cropper-btn cancel" onClick={() => { setIsCropping(false); setImageSrc(null); }}>
                                <X size={20} /> Cancel
                            </button>
                            <button className="cropper-btn save" onClick={uploadCroppedImage} disabled={uploading}>
                                {uploading ? <Loader size={20} className="animate-spin" /> : <><Check size={20} /> Crop & Save</>}
                            </button>
                        </div>
                    </div>
                </div>
            )}
        </div>
    );
};
