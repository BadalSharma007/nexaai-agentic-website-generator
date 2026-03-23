'use client';

import { useState } from 'react';
import { motion } from 'framer-motion';
import { ArrowRight, Mail, Phone, MapPin, Globe, Users, Linkedin, Twitter, Github } from 'lucide-react';

export default function ContactPage() {
  const [name, setName] = useState('');
  const [email, setEmail] = useState('');
  const [message, setMessage] = useState('');
  const [isSubmitting, setIsSubmitting] = useState(false);

  const handleSubmit = async (e: React.FormEvent<HTMLFormElement>) => {
    e.preventDefault();
    setIsSubmitting(true);
    try {
      // Implement your contact form submission logic here
      console.log('Form submitted:', { name, email, message });
    } catch (error) {
      console.error('Error submitting form:', error);
    } finally {
      setIsSubmitting(false);
    }
  };

  return (
    <main className="bg-[#080808] text-[#ffffff] min-h-screen">
      <nav className="fixed top-0 left-0 right-0 bg-[#080808] py-4 flex justify-between items-center">
        <ul className="flex items-center space-x-8">
          <li>
            <a href="#" className="text-[#9ca3af] hover:text-[#ffffff] transition duration-200">
              Services
            </a>
          </li>
          <li>
            <a href="#" className="text-[#9ca3af] hover:text-[#ffffff] transition duration-200">
              Pricing
            </a>
          </li>
          <li>
            <a href="#" className="text-[#9ca3af] hover:text-[#ffffff] transition duration-200">
              Blog
            </a>
          </li>
          <li>
            <a href="#" className="text-[#9ca3af] hover:text-[#ffffff] transition duration-200">
              About
            </a>
          </li>
          <li>
            <a href="#" className="text-[#9ca3af] hover:text-[#ffffff] transition duration-200">
              Contact
            </a>
          </li>
        </ul>
        <button className="bg-[#ffffff] text-[#000000] py-2 px-4 rounded-md hover:bg-[#cccccc] transition duration-200">
          Get Template
        </button>
      </nav>
      <section className="pt-24 pb-12">
        <motion.h1
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.5 }}
          className="text-[40px] md:text-[56px] font-bold text-center mb-4"
        >
          Get in Touch
        </motion.h1>
        <motion.p
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.5, delay: 0.2 }}
          className="text-[#9ca3af] text-center mb-8"
        >
          Contact us for any questions or inquiries
        </motion.p>
      </section>
      <section className="pb-12">
        <div className="max-w-[800px] mx-auto p-4 md:p-8 bg-[#0f172a] rounded-md shadow-md">
          <form onSubmit={handleSubmit}>
            <div className="flex flex-col mb-4">
              <label className="text-[#9ca3af] mb-2" htmlFor="name">
                Name
              </label>
              <input
                type="text"
                id="name"
                value={name}
                onChange={(e) => setName(e.target.value)}
                className="bg-[#0f172a] border border-[rgba(255,255,255,0.08)] py-2 px-4 rounded-md focus:outline-none focus:ring-[#ffffff] focus:ring-1"
              />
            </div>
            <div className="flex flex-col mb-4">
              <label className="text-[#9ca3af] mb-2" htmlFor="email">
                Email
              </label>
              <input
                type="email"
                id="email"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                className="bg-[#0f172a] border border-[rgba(255,255,255,0.08)] py-2 px-4 rounded-md focus:outline-none focus:ring-[#ffffff] focus:ring-1"
              />
            </div>
            <div className="flex flex-col mb-4">
              <label className="text-[#9ca3af] mb-2" htmlFor="message">
                Message
              </label>
              <textarea
                id="message"
                value={message}
                onChange={(e) => setMessage(e.target.value)}
                className="bg-[#0f172a] border border-[rgba(255,255,255,0.08)] py-2 px-4 rounded-md focus:outline-none focus:ring-[#ffffff] focus:ring-1 h-32"
              />
            </div>
            <button
              type="submit"
              disabled={isSubmitting}
              className="bg-[#ffffff] text-[#000000] py-2 px-4 rounded-md hover:bg-[#cccccc] transition duration-200 w-full"
            >
              {isSubmitting ? 'Submitting...' : 'Submit'}
            </button>
          </form>
        </div>
      </section>
      <section className="pb-12">
        <div className="max-w-[800px] mx-auto p-4 md:p-8 bg-[#0f172a] rounded-md shadow-md">
          <h2 className="text-[24px] font-bold mb-4">Office Information</h2>
          <p className="text-[#9ca3af] mb-4">
            <MapPin className="inline-block mr-2" size={20} />
            123 Main St, Anytown, USA 12345
          </p>
          <p className="text-[#9ca3af] mb-4">
            <Phone className="inline-block mr-2" size={20} />
            +1 (555) 123-4567
          </p>
          <p className="text-[#9ca3af] mb-4">
            <Mail className="inline-block mr-2" size={20} />
            <a href="mailto:info@example.com" className="text-[#9ca3af] hover:text-[#ffffff] transition duration-200">
              info@example.com
            </a>
          </p>
        </div>
      </section>
      <section className="pb-12">
        <div className="max-w-[800px] mx-auto p-4 md:p-8 bg-[#0f172a] rounded-md shadow-md">
          <h2 className="text-[24px] font-bold mb-4">Social Links</h2>
          <ul className="flex flex-wrap justify-center mb-4">
            <li className="mr-4 mb-4">
              <a href="#" className="text-[#9ca3af] hover:text-[#ffffff] transition duration-200">
                <Linkedin className="inline-block mr-2" size={20} />
                LinkedIn
              </a>
            </li>
            <li className="mr-4 mb-4">
              <a href="#" className="text-[#9ca3af] hover:text-[#ffffff] transition duration-200">
                <Twitter className="inline-block mr-2" size={20} />
                Twitter
              </a>
            </li>
            <li className="mr-4 mb-4">
              <a href="#" className="text-[#9ca3af] hover:text-[#ffffff] transition duration-200">
                <Github className="inline-block mr-2" size={20} />
                GitHub
              </a>
            </li>
          </ul>
        </div>
      </section>
    </main>
  );
}